"""Write the run report, as the last step: what was asked, the data, the cleaning, what was built,
what the checks said, and what failed and was fixed on the way.

    python report_run.py --request "the user's request, word for word" [--harness NAME] [--model NAME]

Reads work/run_log.jsonl (every script of the skill records itself there), work/profile.json,
work/cleaning_log.json, work/spec.json and the out/ folder. Writes out/RUN_REPORT.md for people
and out/run_report.json for tools (tools that collect several runs into one report).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from importlib import metadata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # also works under python -I
from common import utf8_console, write_json

CHECKS = ("check_app.py", "check_page.py")


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return None


def version(pkg):
    try:
        return metadata.version(pkg)
    except metadata.PackageNotFoundError:
        return None


def arg(entry, name):
    """The value given to a script's option, e.g. arg(entry, "--out")."""
    args = entry.get("args", [])
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else None


def last_ok(entries, script):
    return next((e for e in reversed(entries) if e["script"] == script and e.get("ok")), None)


def problems_of(entries):
    """Failed commands, and whether a later run of the same script succeeded."""
    out, seen = [], set()
    for i, e in enumerate(entries):
        if e.get("ok"):
            continue
        specific = [n[6:] for n in e.get("notes", []) if n.startswith("ERROR ")]
        what = "; ".join(specific[:2]) or e.get("error") or "; ".join(n for n in e.get("notes", []) if n.startswith("FAIL")) or "failed"
        key = (e["script"], what)
        if key in seen:
            continue
        seen.add(key)
        fixed = any(later["script"] == e["script"] and later.get("ok") for later in entries[i + 1:])
        out.append({"script": e["script"], "problem": what, "fixed": fixed})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--request", default="", help="the user's request, word for word")
    ap.add_argument("--harness", default="", help="the agent app, e.g. Claude Code or LM Studio Bionic")
    ap.add_argument("--model", default="", help="the model that ran the skill")
    ap.add_argument("--work", default="work", help="the work folder (default: work)")
    ap.add_argument("--out", default="out", help="the output folder (default: out)")
    a = ap.parse_args()
    utf8_console()
    work, out = Path(a.work), Path(a.out)

    log_file = work / "run_log.jsonl"
    entries = [json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines() if line.strip()] \
        if log_file.exists() else []
    # use the paths the scripts were really given; fall back to the usual ones
    app, page = last_ok(entries, "build_app.py"), last_ok(entries, "build_page.py")
    spec_file = next((arg(e, "--spec") for e in (page, app) if e and arg(e, "--spec")), work / "spec.json")
    clean = last_ok(entries, "clean_data.py")
    clog_file = Path(arg(clean, "--out")).parent / "cleaning_log.json" if clean and arg(clean, "--out") else work / "cleaning_log.json"
    prof = last_ok(entries, "profile_data.py")
    profile = load(arg(prof, "--out") if prof and arg(prof, "--out") else work / "profile.json")
    clog, spec = load(clog_file), load(spec_file)
    times = [datetime.fromisoformat(e["time"]) for e in entries]
    minutes = round((max(times) - min(times)).total_seconds() / 60 + entries[-1].get("seconds", 0) / 60, 1) if times else None
    checks = {}
    for e in entries:
        if e["script"] in CHECKS:
            checks[e["script"]] = {"ok": e.get("ok"), "notes": e.get("notes", [])}
    outputs = {}
    dash_dir = Path(arg(app, "--out") or "out/dashboard") if app else out / "dashboard"
    page_dir = Path(arg(page, "--out") or "out/page") if page else out / "page"
    if (dash_dir / "app.py").exists():
        outputs["dashboard"] = str(dash_dir)
    if (page_dir / "index.html").exists():
        outputs["page"] = str(page_dir / "index.html")
    # steps an agent may skip, and warnings still standing in each script's latest run
    def last(script, ok_only=False):
        idx = [i for i, e in enumerate(entries) if e["script"] == script and (e.get("ok") or not ok_only)]
        return idx[-1] if idx else None
    skipped = []
    for build, check in (("build_app.py", "check_app.py"), ("build_page.py", "check_page.py")):
        b, c = last(build, ok_only=True), last(check)
        if b is not None and (c is None or c < b):
            skipped.append(f"{check} was not run after the last {build}")
    if page and "--narrative" not in page.get("args", []):
        skipped.append("the story text is the automatic draft: build_page.py was not run with --narrative")
        if (work / "narrative.json").exists():
            skipped.append("work/narrative.json was written but not used: run build_page.py again with --narrative work/narrative.json")
    latest = {e["script"]: e for e in entries}
    warnings = sorted({n for e in latest.values() for n in e.get("notes", []) if n.startswith("WARN")})
    report = {
        "time": datetime.now().isoformat(timespec="seconds"), "request": a.request, "harness": a.harness, "model": a.model,
        "python": sys.version.split()[0], "pythons_used": sorted({e["python"] for e in entries if e.get("python")}),
        "skipped": skipped, "warnings": warnings,
        "packages": {p: version(p) for p in ("streamlit", "pandas", "plotly", "pyarrow", "openpyxl")},
        "data": {"file": Path(profile["file"]).name, "rows": profile["rows"], "columns": profile["columns"],
                 "hints": profile.get("hints", [])} if profile else None,
        "cleaning": {"rows_in": clog["rows_in"], "rows_out": clog["rows_out"],
                     "steps": [f"{s['step']}: {s['detail']}" for s in clog["steps"]]} if clog else None,
        "dashboard": {"title": spec.get("title"), "charts": [{"type": c.get("type"), "title": c.get("title", c.get("id"))}
                                                               for c in spec.get("charts", [])],
                      "kpis": [k.get("label") for k in spec.get("kpis", [])],
                      "filters": [f.get("label") or f.get("column") for f in spec.get("filters", [])]} if spec else None,
        "outputs": outputs, "checks": checks, "problems": problems_of(entries),
        "commands": len(entries), "minutes": minutes,
    }
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "run_report.json", report)

    lines = [f"# Run report: {report['dashboard']['title'] if spec else 'dashboard-builder'}", ""]
    who = " · ".join(x for x in (a.harness and f"Harness: {a.harness}", a.model and f"Model: {a.model}") if x)
    pk = ", ".join(f"{p} {v}" for p, v in report["packages"].items() if v)
    lines += [f"{datetime.now():%d %B %Y, %H:%M}" + (f" · {who}" if who else ""), "",
              f"Python {report['python']} ({pk}). {len(entries)} commands"
              + (f" in {minutes} minutes." if minutes is not None else "."), ""]
    if a.request:
        lines += ["## Request", "", "> " + a.request.replace("\n", "\n> "), ""]
    if profile:
        lines += ["## Data", "", f"{report['data']['file']}: {profile['rows']:,} rows × {profile['columns']} columns."]
        lines += [f"- {h}" for h in report["data"]["hints"][:6]] + [""]
    if clog:
        lines += ["## Cleaning", "", f"{clog['rows_in']:,} rows before, {clog['rows_out']:,} after. The input file was not changed."]
        lines += [f"- {s}" for s in report["cleaning"]["steps"]] + [""]
    if spec:
        d = report["dashboard"]
        lines += ["## Built", ""]
        lines += [f"- Charts: " + "; ".join(f"{c['title']} ({c['type']})" for c in d["charts"]),
                  f"- KPI cards: {', '.join(d['kpis']) or 'none'}", f"- Filters: {', '.join(d['filters']) or 'none'}"]
        if "dashboard" in outputs:
            d = Path(outputs["dashboard"])
            lines.append(f"- Streamlit dashboard: {d}. Open it: double-click {d / 'run_dashboard.bat'} (Windows) "
                         f"or run: sh {d / 'run_dashboard.sh'} (macOS, Linux).")
        if "page" in outputs:
            lines.append(f"- One-page site (dashboard and story): {outputs['page']}. Open it in a browser.")
        lines.append("")
    lines += ["## Checks", ""]
    for name in CHECKS:
        if name in checks:
            c = checks[name]
            lines.append(f"- {name}: {'all passed' if c['ok'] else 'FAILED'}" + ("" if not c["notes"] else
                         " (" + "; ".join(c["notes"][:4]) + ")"))
    if not checks:
        lines.append("- No check was run.")
    if skipped:
        lines += ["", "## Steps skipped", ""] + [f"- {s}" for s in skipped]
    if warnings:
        lines += ["", "## Warnings", ""] + [f"- {w}" for w in warnings[:8]]
    lines += ["", "## Problems on the way", ""]
    lines += [f"- {p['script']}: {p['problem']} → {'fixed on a later try' if p['fixed'] else 'NOT fixed'}"
              for p in report["problems"]] or ["- None."]
    (out / "RUN_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    open_problems = [p for p in report["problems"] if not p["fixed"]]
    print(f"Run report written to {out / 'RUN_REPORT.md'} and {out / 'run_report.json'}: {len(entries)} commands, "
          f"{len(report['problems'])} problem(s) on the way, {len(open_problems)} not fixed.")
    for s in skipped:
        print(f"SKIPPED: {s}")


if __name__ == "__main__":
    main()
