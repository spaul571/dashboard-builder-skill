"""Write a ready-to-run Streamlit dashboard from the cleaned data and a spec.

    python build_app.py --data work/clean.parquet --spec work/spec.json --out out/dashboard

Checks the spec against the data first (columns, types, chart types) and draws every
chart once, so mistakes show up here with a clear message instead of in the browser.
The output folder holds everything the app needs; the input files are not changed.
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # also works under python -I
from common import TEMPLATES, fail, note, read_json, read_table, run_logged, utf8_console, write_json

sys.path.insert(0, str(TEMPLATES))
import charts  # noqa: E402

APP_FILES = ("app.py", "charts.py", "facts.py", "theme.py")


def load_checked(data, spec_file):
    """Read data and spec, fill in defaults, and stop with every problem listed if the spec is wrong."""
    df, _ = read_table(data)
    spec = charts.normalize_spec(read_json(spec_file, "spec"), df)
    errors, warnings = charts.validate(spec, df)
    if not errors:
        for ch in spec["charts"]:
            try:
                charts.build(ch, df)
            except charts.NoData:
                warnings.append(f"chart '{ch['id']}' has no rows to show (check its 'where' condition)")
            except Exception as e:  # report every chart problem, not just the first
                errors.append(f"chart '{ch['id']}' ({ch['type']}) failed: {type(e).__name__}: {e}")
    for w in warnings:
        print(f"WARNING: {w}")
        note(f"WARNING {w}")
    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
            note(f"ERROR {e}")
        fail(f"{len(errors)} problem(s) in {spec_file}; fix them and run again", 1)
    return df, spec


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", required=True, help="cleaned data from clean_data.py (Parquet or CSV)")
    ap.add_argument("--spec", required=True, help="dashboard spec (JSON), see templates/spec_example.json")
    ap.add_argument("--out", default="out/dashboard", help="folder to write the app into")
    a = ap.parse_args()
    utf8_console()

    df, spec = load_checked(a.data, a.spec)
    out = Path(a.out)
    if (out / "data.parquet").resolve() == Path(a.data).resolve():
        fail("--out must not be the folder that holds the input data")
    (out / ".streamlit").mkdir(parents=True, exist_ok=True)
    for name in APP_FILES:
        shutil.copy(TEMPLATES / name, out / name)
    shutil.copy(TEMPLATES / "config.toml", out / ".streamlit" / "config.toml")
    write_json(out / "spec.json", spec)
    df.to_parquet(out / "data.parquet", index=False)
    log = Path(a.data).resolve().parent / "cleaning_log.json"
    if log.exists():
        shutil.copy(log, out / "cleaning_log.json")
    # double-click starters that use this same Python, so users never need to know which Python has the packages
    for name, newline in (("run_dashboard.bat", "\r\n"), ("run_dashboard.sh", "\n")):
        text = (TEMPLATES / name).read_text(encoding="utf-8").replace("__PYTHON__", sys.executable)
        with open(out / name, "w", encoding="utf-8", newline=newline) as f:
            f.write(text)
    os.chmod(out / "run_dashboard.sh", 0o755)

    types = sorted({c["type"] for c in spec["charts"]})
    print(f"Dashboard written to {out}: {len(spec['charts'])} charts ({', '.join(types)}), "
          f"{len(spec['kpis'])} KPI cards, {len(spec['filters'])} filters, {len(df):,} rows.")
    print(f'Check it:  "{sys.executable}" "{Path(__file__).parent / "check_app.py"}" "{out}"')
    print(f"Open it:   double-click {out / 'run_dashboard.bat'} (Windows) or run: sh {out / 'run_dashboard.sh'} "
          "(macOS, Linux). It opens http://localhost:8501.")


if __name__ == "__main__":
    run_logged(main)
