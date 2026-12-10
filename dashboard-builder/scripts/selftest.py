"""Check that the skill works on this computer: run every step (both outputs and the run report) and two guard checks on a small,
messy loans.csv made on the fly (numbers as text, Bangla digits, day-first dates, label spellings,
a duplicate, a Total row, empty cells), with templates/spec_example.json and narrative_example.json.

    python selftest.py [--keep]

Works in a temporary folder that is deleted afterwards (--keep keeps it). Exit code 0 = all good.
"""
from __future__ import annotations

import csv
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent / "templates"
BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def make_loans(path):
    rnd = random.Random(7)
    branches = ["Dhaka", "Chattogram", "Khulna", "Rajshahi", "Sylhet", "Barishal"]
    rows, total = [], 0
    for i in range(600):
        month, day = divmod(i % 24, 12)
        amount = rnd.randrange(50, 2000) * 1000
        total += amount
        npl = rnd.random() < 0.15
        rows.append({
            "disbursement_date": f"{rnd.randint(1, 28):02d}/{day + 1:02d}/{2024 + month}",
            "branch": rnd.choice(branches + ["dhaka", " Dhaka  "]),
            "product_type": rnd.choice(["SME", "Agriculture", "Home", "Personal"]),
            "borrower": f"Borrower {rnd.randrange(1, 120):03d}",
            "amount": (f"৳ {amount:,}" if i % 7 == 0 else f"{amount}".translate(BN) if i % 11 == 0 else f"{amount:,}"),
            "outstanding": "" if i % 13 == 0 else str(round(amount * rnd.uniform(0.1, 1.0))),
            "status": "NPL" if npl else "Performing",
        })
    rows += rows[:3]
    rows.append({"disbursement_date": "", "branch": "Total", "product_type": "", "borrower": "",
                 "amount": f"{total:,}", "outstanding": "", "status": ""})
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    keep = "--keep" in sys.argv
    tmp = Path(tempfile.mkdtemp(prefix="dashboard-builder-selftest-"))
    make_loans(tmp / "loans.csv")
    (tmp / "work").mkdir()
    (tmp / "work" / "clean_plan.json").write_text('[{"op": "drop_rows", "column": "branch", "in": ["Total"]}]',
                                                 encoding="utf-8")
    py, s = sys.executable, str(HERE)
    steps = [
        ("profile", [py, f"{s}/profile_data.py", "loans.csv", "--out", "work/profile.json"]),
        ("clean", [py, f"{s}/clean_data.py", "loans.csv", "--plan", "work/clean_plan.json", "--out", "work/clean.parquet"]),
        ("build, check and report (run_all)", [py, f"{s}/run_all.py", "--data", "work/clean.parquet", "--spec",
                              str(TEMPLATES / "spec_example.json"), "--narrative", str(TEMPLATES / "narrative_example.json"),
                              "--request", "Here is loans.csv. Build a dashboard showing monthly disbursement trend, NPL % "
                              "by branch, and the top 10 borrowers, with a filter for product type.",
                              "--harness", "selftest", "--model", "none"]),
    ]
    (tmp / "work" / "bad_narrative.json").write_text(
        '{"headline": "x", "first_line": "y", "sections": [{"chart": "trend", "text": "{trend.peak%}"}]}', encoding="utf-8")
    must_fail = [
        ("a misspelled file name is caught", [py, f"{s}/clean_data.py", "loan.csv", "--out", "work/x.parquet"], "Did you mean"),
        ("a broken narrative is caught", [py, f"{s}/build_page.py", "--data", "work/clean.parquet", "--spec",
                                          str(TEMPLATES / "spec_example.json"), "--out", "out/bad",
                                          "--narrative", "work/bad_narrative.json"], "broken placeholder"),
    ]
    failed = 0
    for name, cmd in steps:
        r = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, encoding="utf-8", errors="replace")
        ok = r.returncode == 0
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            print("      " + "\n      ".join((r.stdout + r.stderr).strip().splitlines()[-12:]))
            break
    if not failed:
        for name, cmd, expect in must_fail:
            r = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, encoding="utf-8", errors="replace")
            ok = r.returncode != 0 and expect in (r.stdout + r.stderr)
            failed += not ok
            print(f"{'PASS' if ok else 'FAIL'}  {name}")
    if keep:
        print(f"Files kept in {tmp}")
    else:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\nThe skill works on this computer." if not failed else "\nSelf-test failed; see the lines above.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
