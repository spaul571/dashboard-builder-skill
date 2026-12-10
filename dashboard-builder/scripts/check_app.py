"""Check that a generated dashboard starts and runs without errors.

    python check_app.py out/dashboard [--timeout 90]

Checks, in order: the files are there; settings allow no telemetry and no prompts; the
code holds no web addresses; the app runs headless with no exception; every filter can
be changed without an error; the Streamlit server starts and answers its health check;
the original data file is unchanged. Exit code 0 means every check passed.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # also works under python -I
from common import fail, install_hint, note, run_logged, sha256, utf8_console

FILES = ("app.py", "charts.py", "facts.py", "theme.py", "spec.json", "data.parquet", ".streamlit/config.toml")
results = []


def report(ok, what, detail=""):
    word = {True: "PASS", False: "FAIL", None: "WARN"}[ok]
    results.append(ok)
    print(f"{word}  {what}" + (f": {detail}" if detail else ""))
    if ok is not True:
        note(f"{word} {what}" + (f": {detail}" if detail else ""))


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def run_app(app, timeout):
    os.environ.setdefault("STREAMLIT_LOGGER_LEVEL", "error")
    from streamlit.testing.v1 import AppTest
    # hide the harmless "missing ScriptRunContext" warning, so agents do not mistake it for an error
    logging.getLogger("streamlit.runtime.scriptrunner_utils.script_run_context").setLevel(logging.ERROR)
    at = AppTest.from_file(str(app), default_timeout=timeout)
    at.run()
    return at


def errors_of(at):
    return [f"{e.value}" for e in at.exception]


def try_filters(at):
    """Change every sidebar filter once; return (number changed, list of errors)."""
    changed, errors = 0, []
    for w in list(at.sidebar.multiselect):
        if w.options:
            w.set_value([w.options[0]]).run()
            changed += 1
            errors += errors_of(at)
            w.set_value([]).run()
    for w in list(at.sidebar.selectbox):
        if len(w.options) > 1:
            other = w.options[-1] if w.value != w.options[-1] else w.options[0]
            w.select(other).run()
            changed += 1
            errors += errors_of(at)
    for w in list(at.sidebar.slider):
        lo, hi = w.value
        if hi > lo:
            w.set_value((lo, lo + (hi - lo) / 2)).run()
            changed += 1
            errors += errors_of(at)
    return changed, errors


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("app_dir", help="folder written by build_app.py")
    ap.add_argument("--timeout", type=int, default=90, help="seconds allowed for each run")
    a = ap.parse_args()
    utf8_console()
    root = Path(a.app_dir).resolve()
    try:
        import streamlit  # noqa: F401
    except ImportError:
        fail(f"Streamlit is missing in this Python. Install the skill's packages once:\n  {install_hint()}")

    missing = [f for f in FILES if not (root / f).exists()]
    report(not missing, "files", f"missing {', '.join(missing)}" if missing else "all present")
    if missing:
        sys.exit(1)

    cfg = (root / ".streamlit" / "config.toml").read_text(encoding="utf-8")   # no tomllib: works on Python < 3.11
    ok = bool(re.search(r"(?m)^\s*gatherUsageStats\s*=\s*false\b", cfg) and re.search(r"(?m)^\s*headless\s*=\s*true\b", cfg))
    report(ok, "settings", "telemetry off, headless" if ok else "set browser.gatherUsageStats = false and server.headless = true")

    urls = [m for f in ("app.py", "charts.py", "facts.py", "theme.py")
            for m in re.findall(r"https?://[^\s\"')]+", (root / f).read_text(encoding="utf-8"))
            if not re.match(r"https?://(localhost|127\.0\.0\.1)", m)]
    report(not urls, "no web addresses in the code", ", ".join(urls[:3]))

    spec = json.loads((root / "spec.json").read_text(encoding="utf-8"))
    types = {c["type"] for c in spec.get("charts", [])}
    report(len(types) >= 3 or None, "chart types", f"{len(types)}: {', '.join(sorted(types))}")
    report(bool(spec.get("filters")) or None, "filters", str(len(spec.get("filters", []))))
    report(bool(spec.get("kpis")) or None, "KPI cards", str(len(spec.get("kpis", []))))
    try:   # same rule as build_app: averages across very different groups mean little
        sys.path.insert(0, str(root))
        import charts as app_charts
        import pandas as pd
        mix = [w for w in app_charts.validate(spec, pd.read_parquet(root / "data.parquet"))[1] if "mixes different things" in w]
        report(not mix or None, "no mixed averages", " | ".join(mix[:2]))
    except Exception as e:   # an old app folder without this rule: say so, do not fail
        report(None, "no mixed averages", f"not checked ({type(e).__name__}: {e})")

    try:
        from streamlit.testing.v1 import AppTest  # noqa: F401  (Streamlit 1.28+)
    except ImportError:
        report(None, "app runs headless", "this Streamlit is older than 1.28 and has no headless test; "
               "only the server check runs")
    else:
        run_headless(root, a.timeout)
    check_server(root, a.timeout)
    check_input(root)

    failed = results.count(False)
    import streamlit
    print(f"\n{'All checks passed' if not failed else f'{failed} check(s) failed'}"
          f"{f' ({results.count(None)} warning(s))' if results.count(None) else ''} "
          f"with Streamlit {streamlit.__version__} on {sys.executable}.")
    print(f"Open it: double-click {root / 'run_dashboard.bat'} (Windows) or run: sh {root / 'run_dashboard.sh'} (macOS, Linux).")
    sys.exit(1 if failed else 0)


def run_headless(root, timeout):
    try:
        at = run_app(root / "app.py", timeout)
        errs = errors_of(at)
        shown = len(at.get("plotly_chart"))
        report(not errs, "app runs headless", "; ".join(errs[:3]) if errs else
               f"{len(at.metric)} KPI cards, {shown} charts drawn, {len(at.info)} empty-chart notes")
        n, errs = try_filters(at)
        report(not errs, "filters can be changed", "; ".join(errs[:3]) if errs else f"{n} filters changed and re-run")
    except Exception as e:   # AppTest itself failed: report it as a failed check
        report(False, "app runs headless", f"{type(e).__name__}: {e}")


def check_server(root, timeout):
    port = free_port()
    log = root / "server_check.log"
    with open(log, "w", encoding="utf-8") as out:
        proc = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless", "true",
                                 "--server.port", str(port), "--server.address", "127.0.0.1",
                                 "--browser.gatherUsageStats", "false"], cwd=root, stdout=out, stderr=subprocess.STDOUT)
        healthy, start = False, time.time()
        try:
            while time.time() - start < timeout and proc.poll() is None:
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/_stcore/health", timeout=3) as r:
                        healthy = r.read().decode().strip() == "ok"
                        break
                except OSError:
                    time.sleep(1)
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
    tail = log.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-3:]
    report(healthy, "server starts", f"health check ok on port {port}" if healthy else " | ".join(tail) or "no answer")


def check_input(root):
    clog = root / "cleaning_log.json"
    if not clog.exists():
        report(None, "input file unchanged", "no cleaning_log.json, so not checked")
        return
    c = json.loads(clog.read_text(encoding="utf-8"))
    src = Path(c["input"])
    if src.exists():
        report(sha256(src) == c["input_sha256"], "input file unchanged", src.name)
    else:
        report(None, "input file unchanged", f"{src} not found, so not checked")


if __name__ == "__main__":
    run_logged(main)
