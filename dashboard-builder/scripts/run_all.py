"""Steps 5 to 7 in one command: build, check and report, stopping at the first failure.

    python run_all.py --data work/clean.parquet --spec work/spec.json --request "the user's request"
                      [--page] [--narrative work/narrative.json] [--harness NAME] [--model NAME] [--out out]

Runs build_app.py and check_app.py; with --page (or --narrative) also build_page.py and check_page.py.
Then it always runs report_run.py, even after a failure, so out/RUN_REPORT.md shows what happened.
The last line says ALL STEPS PASSED, or what to fix.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(script, *args):
    print(f"\n=== {script} {' '.join(args)}", flush=True)
    return subprocess.run([sys.executable, str(HERE / script), *args]).returncode == 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", required=True, help="cleaned data from clean_data.py")
    ap.add_argument("--spec", required=True, help="the dashboard spec (JSON)")
    ap.add_argument("--request", default="", help="the user's request, word for word (for the run report)")
    ap.add_argument("--page", action="store_true", help="also build the one-page website (dashboard and story)")
    ap.add_argument("--narrative", help="narrative.json for the story (implies --page)")
    ap.add_argument("--harness", default="", help="the agent app, for the run report")
    ap.add_argument("--model", default="", help="the model, for the run report")
    ap.add_argument("--out", default="out", help="output folder (default: out)")
    a = ap.parse_args()
    out = Path(a.out)

    steps = [("build_app.py", "--data", a.data, "--spec", a.spec, "--out", str(out / "dashboard")),
             ("check_app.py", str(out / "dashboard"))]
    if a.page or a.narrative:
        steps += [("build_page.py", "--data", a.data, "--spec", a.spec, "--out", str(out / "page"))
                  + (("--narrative", a.narrative) if a.narrative else ()),
                  ("check_page.py", str(out / "page"))]
    failed = next((s[0] for s in steps if not run(*s)), None)
    run("report_run.py", "--request", a.request, "--harness", a.harness, "--model", a.model, "--out", str(out))

    if failed:
        print(f"\nNOT FINISHED: {failed} failed. Fix what it says above, then run run_all.py again.")
        sys.exit(1)
    if (a.page or a.narrative) and not a.narrative:
        print(f"\nNEXT: write work/narrative.json from {out / 'page' / 'facts.json'} (see references/story.md), "
              "then run run_all.py again with --narrative work/narrative.json.")
    print("\nALL STEPS PASSED.")


if __name__ == "__main__":
    main()
