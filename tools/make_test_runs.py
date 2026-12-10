"""Dev tool: create or refresh the four harness test folders.

    python tools/make_test_runs.py [--round N]

Creates ../skill-test-runs/{claude-crime, claude-food, bionic-crime, bionic-food}, each with a copy
of its dataset (copied only once, so a changed file is never hidden). The claude-* folders also get
the current skill in .claude/skills/dashboard-builder, refreshed on every run. The test folders sit
outside this project so that this project's CLAUDE.md does not leak into the test sessions.
With --round 2 (3, ...) the folders get a suffix (bionic-food-r2, ...), so earlier runs stay as evidence.
"""
import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT.parent / "skill-test-runs"
DATA = {"crime": ROOT / "datasets" / "bangladesh-crime" / "Bangladesh_Crime_Statistics_Jan2019-Sep2026.xlsx",
        "food": ROOT / "datasets" / "wfp-food-prices-bd" / "wfp_food_prices_bgd.csv"}

ap = argparse.ArgumentParser(description="create or refresh the harness test folders")
ap.add_argument("--round", type=int, default=1, help="test round; 2 and up get a -rN suffix")
suffix = "" if ap.parse_args().round <= 1 else f"-r{ap.parse_args().round}"
for harness in ("claude", "bionic"):
    for name, src in DATA.items():
        run = RUNS / f"{harness}-{name}{suffix}"
        run.mkdir(parents=True, exist_ok=True)
        if not (run / src.name).exists():
            shutil.copy2(src, run / src.name)
        if harness == "claude":
            skill = run / ".claude" / "skills" / "dashboard-builder"
            shutil.rmtree(skill, ignore_errors=True)
            shutil.copytree(ROOT / "dashboard-builder", skill, ignore=shutil.ignore_patterns("__pycache__"))
        print("ready:", run)
