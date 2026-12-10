"""Check the one-page website made by build_page.py (dashboard on top, story below).

    python check_page.py out/page

Checks: the files are there; every dashboard view and every story chart holds data, and each story
chart has its CSV; the page loads nothing from the web; no placeholder is left unfilled; no number
was typed into the story by hand (warning only); the original data file is unchanged.
Exit code 0 means every check passed.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # also works under python -I
from common import note, run_logged, sha256, utf8_console

PLACEHOLDER = re.compile(r"\{([a-z0-9_]+)\.([a-z0-9_]+)\}")
REMOTE = re.compile(r"<(script|link|img|iframe|source|video|audio|embed)\b[^>]*\b(src|href)\s*=\s*[\"']?(https?:)?//", re.I)
YEAR = re.compile(r"^(1[89]|20|21)\d\d$")
results = []


def report(ok, what, detail=""):
    word = {True: "PASS", False: "FAIL", None: "WARN"}[ok]
    results.append(ok)
    print(f"{word}  {what}" + (f": {detail}" if detail else ""))
    if ok is not True:
        note(f"{word} {what}" + (f": {detail}" if detail else ""))


def has_data(trace):
    for key in ("x", "y", "z", "values", "q1", "median"):
        v = trace.get(key)
        if isinstance(v, list) and len(v):
            return True
        if isinstance(v, dict) and v.get("bdata"):      # Plotly's compact typed arrays
            return True
    return False


def check_dashboard(page):
    m = re.search(r'<script type="application/json" id="views">(.*?)</script>', page, re.S)
    try:
        v = json.loads(m.group(1))
    except (AttributeError, json.JSONDecodeError) as e:
        report(False, "dashboard", f"the page's data block is missing or broken ({e})")
        return
    bad = [f"{view['name']}: {cid}" for view in v["views"] for cid, c in view["charts"].items()
           if not any(has_data(t) for t in c["fig"].get("data", []))]
    missing = [cid for cid in v["charts"] if f'id="chart-{cid}"' not in page]
    shown = sum(len(view["charts"]) for view in v["views"])
    report(not bad and not missing and shown > 0, "dashboard charts",
           "; ".join(bad[:3] + [f"{c} has no place on the page" for c in missing]) if bad or missing
           else f"{len(v['charts'])} charts × {len(v['views'])} view(s), all with data")
    empty = [view["name"] for view in v["views"] if not view["charts"]]
    if empty:
        report(None, "dashboard views with no chart", ", ".join(empty[:5]))
    report(all(len(view["kpis"]) == len(v["views"][0]["kpis"]) for view in v["views"]), "KPI cards",
           f"{len(v['views'][0]['kpis'])} per view")


def check_story(root, page):
    blocks = re.findall(r'<script type="application/json" data-story-chart="s-([a-z0-9_]+)">(.*?)</script>', page, re.S)
    bad = []
    for cid, text in blocks:
        try:
            if not any(has_data(t) for t in json.loads(text).get("data", [])):
                bad.append(f"{cid} has no data")
        except json.JSONDecodeError as e:
            bad.append(f"{cid} is not valid JSON ({e.msg})")
        if f'id="s-{cid}"' not in page:
            bad.append(f"{cid} has no place on the page")
        if not (root / "data" / f"{cid}.csv").exists():
            bad.append(f"{cid} has no CSV")
    report(bool(blocks) and not bad, "story charts", "; ".join(bad) if bad else f"{len(blocks)} charts with data and CSV files")

    left = sorted(set(m.group(0) for m in PLACEHOLDER.finditer(page)))
    report(not left, "placeholders filled", ", ".join(left[:5]))
    n = json.loads((root / "narrative_used.json").read_text(encoding="utf-8"))
    texts = [n.get("headline", ""), n.get("standfirst", ""), n.get("closing", "")] + \
            [s.get(k, "") for s in n.get("sections", []) for k in ("heading", "text")]
    typed = sorted({x for t in texts for x in re.findall(r"\d[\d,.]*\d|\d", PLACEHOLDER.sub("", str(t)))
                    if not YEAR.match(x.replace(",", ""))})
    if all("{" not in str(t) for t in texts):
        report(None, "story text", "draft made of the automatic captions; write narrative.json for a real story")
    else:
        report(not typed or None, "numbers come from the data", f"typed by hand: {', '.join(typed[:8])}" if typed
               else "all numbers in the text are placeholders")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("page_dir", help="folder written by build_page.py")
    a = ap.parse_args()
    utf8_console()
    root = Path(a.page_dir).resolve()

    missing = [f for f in ("index.html", "assets/plotly.min.js", "facts.json", "narrative_used.json")
               if not (root / f).exists()]
    report(not missing, "files", f"missing {', '.join(missing)}" if missing else "all present")
    if missing:
        sys.exit(1)
    page = (root / "index.html").read_text(encoding="utf-8")
    check_dashboard(page)
    check_story(root, page)

    remote = [m.group(0)[:80] for m in REMOTE.finditer(page)] + re.findall(r"url\(\s*[\"']?https?://[^)]+\)", page)
    report(not remote, "nothing loaded from the web", "; ".join(remote[:3]))

    clog = root / "cleaning_log.json"
    if clog.exists():
        c = json.loads(clog.read_text(encoding="utf-8"))
        src = Path(c["input"])
        report(sha256(src) == c["input_sha256"] if src.exists() else None, "input file unchanged",
               src.name if src.exists() else f"{src} not found, so not checked")
    else:
        report(None, "input file unchanged", "no cleaning_log.json, so not checked")

    failed = results.count(False)
    print(f"\n{'All checks passed' if not failed else f'{failed} check(s) failed'}"
          f"{f' ({results.count(None)} warning(s))' if results.count(None) else ''}.")
    print(f"Open {root / 'index.html'} in a browser.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    run_logged(main)
