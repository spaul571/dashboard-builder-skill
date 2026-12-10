"""Build a one-page website, like a data-story site: the dashboard first (it fits one screen), then the story.

    python build_page.py --data work/clean.parquet --spec work/spec.json --out out/page [--narrative work/narrative.json]

Top: KPI cards and the charts in a grid with a caption each, and a drop-down for the main filter (the
first 'select' filter, else the first 'multiselect' one; every value is computed in advance).
Below: the story, with a headline, a standfirst, one section per chart with its text, a closing line
and the data notes. Without --narrative the story text is the automatic captions; out/page/facts.json
lists the facts, so write narrative.json from it (see references/story.md) and run again with
--narrative. Numbers enter the text only as placeholders such as {trend.peak}, so every number is
computed. The page opens from a file, needs no server and loads nothing from the web.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import string
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # also works under python -I
# common first: if a package is missing, it prints the install command instead of a traceback
from common import TEMPLATES, fail, note, read_json, run_logged, short, utf8_console, write_json
import plotly  # noqa: E402
import plotly.io as pio  # noqa: E402
from build_app import load_checked

import charts  # noqa: E402  (templates folder is on sys.path via build_app)
import facts  # noqa: E402

PLACEHOLDER = re.compile(r"\{([a-z0-9_]+)\.([a-z0-9_]+)\}")
YEAR = re.compile(r"^(1[89]|20|21)\d\d$")
MAX_VIEWS = 40


# ---------------------------------------------------------------------------
# dashboard part: views computed in advance for one drop-down
# ---------------------------------------------------------------------------
def facet_of(spec):
    for kind in ("select", "multiselect"):
        for f in spec.get("filters", []):
            if f["type"] == kind:
                return f
    return None


def views_of(df, f):
    """[(name, rows)] for the drop-down, the index shown first, and a note on values left out."""
    if not f:
        return [("All", df)], 0, ""
    col = f["column"]
    counts = df[col].dropna().astype(str).value_counts()
    keep = sorted(counts.index[:MAX_VIEWS])
    left_out = f" ({MAX_VIEWS} most common of {len(counts)})" if len(counts) > MAX_VIEWS else ""
    views = ([] if f["type"] == "select" else [("All", df)]) + [(v, df[df[col].astype(str) == v]) for v in keep]
    if f["type"] == "select":
        start = f.get("default") if f.get("default") in keep else counts.index[0]
        return views, keep.index(start) if start in keep else 0, left_out
    return views, 0, left_out


def one_view(spec, rows):
    out = {"kpis": [{"label": k["label"], "value": facts.kpi_text(rows, k)} for k in spec["kpis"]], "charts": {}}
    for ch in spec["charts"]:
        try:
            fig, table, chart_note = charts.build(ch, rows, height="auto")
        except charts.NoData:
            continue
        caption = " ".join(w for w in (facts.caption(ch, facts.chart_facts(ch, table)), chart_note) if w)
        out["charts"][ch["id"]] = {"fig": json.loads(pio.to_json(fig, validate=False)), "caption": caption}
    return out


# ---------------------------------------------------------------------------
# story part: facts, narrative and sections, for the dashboard's default view
# ---------------------------------------------------------------------------
def compute(df, spec, log, scope):
    dates = df[spec["date"]].dropna() if spec.get("date") else None
    data = {"rows": f"{len(df):,}", "columns": str(len(df.columns))}
    if scope:
        data["scope"] = "; ".join(scope)
    if dates is not None and len(dates):
        data.update(first=f"{dates.min():%b %Y}", last=f"{dates.max():%b %Y}")
    if spec.get("source"):
        data["source"] = spec["source"]
    if log:
        data["rows_original"] = f"{log['rows_in']:,}"
        if log["rows_out"] < log["rows_in"]:
            data["rows_removed"] = f"{log['rows_in'] - log['rows_out']:,}"
    found, built = {"data": data, "kpi": facts.kpi_facts(df, spec["kpis"])}, {}
    for ch in spec["charts"]:
        try:
            fig, table, chart_note = charts.build(ch, df)
        except charts.NoData:
            print(f"WARNING: chart '{ch['id']}' has no rows in the story's view and is left out of the story")
            continue
        f = facts.chart_facts(ch, table)
        found[ch["id"]] = {"title": ch["title"], "type": ch["type"], "caption": facts.caption(ch, f),
                           "note": chart_note, "facts": f}
        built[ch["id"]] = (fig, table)
    return found, built


def values(found):
    vals = {}
    for group, body in found.items():
        for k, v in (body.get("facts", body) if isinstance(body, dict) else {}).items():
            vals[(group, k)] = str(v)
    return vals


def draft(spec, found):
    data = found["data"]
    span = f" from {data['first']} to {data['last']}" if "first" in data else ""
    return {"headline": spec["title"],
            "standfirst": spec.get("subtitle") or f"What {data['rows']} rows of data{span} show.",
            "sections": [{"chart": cid, "heading": body["title"], "text": " ".join(x for x in (body["caption"], body["note"]) if x)}
                         for cid, body in found.items() if cid not in ("data", "kpi")]}


def check_narrative(n, found, vals):
    if not isinstance(n, dict) or not isinstance(n.get("sections"), list):
        return ['narrative.json must be an object with "headline", "standfirst" and a list of "sections"'], []
    errors, ok_charts = [], [c for c in found if c not in ("data", "kpi")]
    extra = sorted(set(n) - {"headline", "standfirst", "sections", "closing"})
    if extra:
        errors.append(f"unknown key(s) {', '.join(map(repr, extra))}; narrative.json takes only headline, standfirst, "
                      "sections and closing")
    errors += [f'"{k}" is missing or empty' for k in ("headline", "standfirst") if not str(n.get(k, "")).strip()]
    texts = [n.get("headline", ""), n.get("standfirst", ""), n.get("closing", "")]
    for i, s in enumerate(n["sections"]):
        if not isinstance(s, dict):
            errors.append(f"section {i + 1} must be an object with chart, heading and text")
            continue
        if set(s) - {"chart", "heading", "text"}:
            errors.append(f"section {i + 1}: unknown key(s) {', '.join(map(repr, sorted(set(s) - {'chart', 'heading', 'text'})))}; "
                          "use chart, heading and text")
        if s.get("chart") and s["chart"] not in ok_charts:
            errors.append(f"section {i + 1}: chart {s['chart']!r} not found. Charts: {', '.join(ok_charts)}")
        texts += [s.get("heading", ""), s.get("text", "")]
    broken = sorted({m for t in texts for m in re.findall(r"\{[^{}]*\}", str(t)) if not PLACEHOLDER.fullmatch(m)})
    if broken:
        errors.append(f"broken placeholder(s) {', '.join(broken)}: write {{chart_id.fact}} exactly, with a fact name "
                      "from facts.json")
    unknown = sorted({m.group(0) for t in texts for m in PLACEHOLDER.finditer(str(t)) if (m.group(1), m.group(2)) not in vals})
    if unknown:
        errors.append(f"unknown placeholders: {', '.join(unknown)}. See facts.json for the valid ones, e.g. "
                      + ", ".join("{%s.%s}" % k for k in list(vals)[:12]))
    typed = sorted({x for t in texts for x in re.findall(r"\d[\d,.]*\d|\d", PLACEHOLDER.sub("", str(t)))
                    if not YEAR.match(x.replace(",", ""))})
    return errors, typed


def fill(text, vals):
    return PLACEHOLDER.sub(lambda m: vals.get((m.group(1), m.group(2)), m.group(0)), str(text))


def paragraphs(text, vals):
    return "\n".join(f"<p>{html.escape(fill(p.strip(), vals))}</p>" for p in str(text).split("\n\n") if p.strip())


def csv_table(ch, table):
    names = {"x": ch.get("x_label") or ch.get("x"), "value": ch.get("y_label"), "series": ch.get("color") or "series",
             "y": ch.get("y") if ch["type"] == "heatmap" else ch.get("y_label"), "raw": "value before shares",
             "period": "period"}
    return table.rename(columns={k: v for k, v in names.items() if k in table.columns and v})


def story_html(spec, n, found, built, vals, out):
    parts = []
    for s in n["sections"]:
        part = ["  <section>"]
        if s.get("heading"):
            part.append(f"    <h2>{html.escape(fill(s['heading'], vals))}</h2>")
        part.append(paragraphs(s.get("text", ""), vals))
        cid = s.get("chart")
        if cid in built:
            fig, table = built[cid]
            csv_table(next(c for c in spec["charts"] if c["id"] == cid), table).to_csv(out / "data" / f"{cid}.csv", index=False)
            fig_json = pio.to_json(fig, validate=False).replace("</", "<\\/")
            chart_note = found[cid]["note"]
            part += [f'    <figure><div class="schart" id="s-{cid}"></div>',
                     f'    <script type="application/json" data-story-chart="s-{cid}">{fig_json}</script>',
                     f'    <p class="chart-link">{html.escape(chart_note) + " " if chart_note else ""}'
                     f'<a href="data/{cid}.csv">Chart data (CSV)</a></p></figure>']
        part.append("  </section>")
        parts.append("\n".join(part))
    if n.get("closing"):
        parts.append(f"  <section>{paragraphs(n['closing'], vals)}</section>")
    return "\n".join(parts)


def about_html(spec, found, log):
    about = []
    if spec.get("source"):
        about.append(f'<p class="note">Source: {html.escape(spec["source"])}.</p>')
    if found["data"].get("scope"):
        about.append(f'<p class="note">The story covers {html.escape(found["data"]["scope"])} '
                     f'({found["data"]["rows"]} rows); the dashboard above can show the other values.</p>')
    if log:
        about.append(f'<p class="note">The original file ({html.escape(Path(log["input"]).name)}) had {log["rows_in"]:,} rows and '
                     f'{log["columns_in"]} columns; after cleaning, {log["rows_out"]:,} rows and {log["columns_out"]} columns '
                     f'remain. The original file was not changed. <a href="data/data.csv">Cleaned data (CSV)</a>.</p>')
        if log["steps"]:
            rows = "".join(f"<tr><td>{html.escape(st['step'])}</td><td>{html.escape(short(st['detail'], 160))}</td>"
                           f"<td>{st['rows_before']:,} → {st['rows_after']:,}</td></tr>" for st in log["steps"])
            about.append(f"<table><tr><th>Cleaning step</th><th>What changed</th><th>Rows</th></tr>{rows}</table>")
    return "\n".join("    " + a for a in about) or '    <p class="note">No data notes.</p>'


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", required=True, help="cleaned data from clean_data.py (Parquet or CSV)")
    ap.add_argument("--spec", required=True, help="the same spec as for the Streamlit dashboard")
    ap.add_argument("--out", default="out/page", help="folder to write the page into")
    ap.add_argument("--narrative", help="narrative.json written from facts.json (see references/story.md)")
    a = ap.parse_args()
    utf8_console()

    df, spec = load_checked(a.data, a.spec)
    out = Path(a.out)
    (out / "assets").mkdir(parents=True, exist_ok=True)
    (out / "data").mkdir(exist_ok=True)
    log_file = Path(a.data).resolve().parent / "cleaning_log.json"
    log = json.loads(log_file.read_text(encoding="utf-8")) if log_file.exists() else None
    if log:
        shutil.copy(log_file, out / "cleaning_log.json")

    # dashboard
    f = facet_of(spec)
    views, start, left_out = views_of(df, f)
    built_views = [dict(one_view(spec, rows), name=name) for name, rows in views]
    if not any(v["charts"] for v in built_views):
        fail("no chart has data in any view; check the spec")

    # story, on the rows the dashboard shows first
    story_df, scope = charts.default_view(df, spec)
    if story_df.empty:
        fail("no rows left after the filters' default values; check the spec's filter defaults")
    found, built = compute(story_df, spec, log, scope)
    write_json(out / "facts.json", found)
    vals = values(found)
    if a.narrative:
        n = read_json(a.narrative, "narrative")
        errors, typed = check_narrative(n, found, vals)
        if errors:
            for e in errors:
                print(f"ERROR: {e}", file=sys.stderr)
                note(f"ERROR {e}")
            fail("fix narrative.json and run again", 1)
        if typed:
            print(f"WARNING: numbers typed into the text ({', '.join(typed[:8])}); use placeholders from facts.json instead")
            note(f"WARNING numbers typed into the narrative: {', '.join(typed[:8])}")
    else:
        n = draft(spec, found)
    write_json(out / "narrative_used.json", n)

    df.to_csv(out / "data" / "data.csv", index=False)
    shutil.copy(Path(plotly.__file__).parent / "package_data" / "plotly.min.js", out / "assets" / "plotly.min.js")
    ids = [c["id"] for c in spec["charts"]]
    cols = 1 if len(ids) == 1 else 3 if len(ids) >= 5 else 2
    widths, rows = charts.grid(spec["charts"], cols)
    cards = "\n".join(
        f'    <div class="card{" wide" if w == 2 else ""}"><h2>{html.escape(c["title"])}</h2>'
        f'<div class="chart" id="chart-{c["id"]}"></div><p class="cap" id="cap-{c["id"]}"></p></div>'
        for c, w in zip(spec["charts"], widths))
    picker = ""
    if f and len(views) > 1:
        options = "".join(f'<option value="{i}"{" selected" if i == start else ""}>{html.escape(name)}</option>'
                          for i, (name, _) in enumerate(views))
        picker = (f'<label class="pick">{html.escape(f["label"])}{html.escape(left_out)} '
                  f'<select id="pick">{options}</select></label>')
    data = json.dumps({"start": start, "charts": ids, "views": built_views}, separators=(",", ":"), ensure_ascii=False)
    page = string.Template((TEMPLATES / "page.html").read_text(encoding="utf-8")).substitute(
        title=html.escape(spec["title"]), subtitle=html.escape(spec.get("subtitle", "")), picker=picker,
        fit=" fit" if len(rows) <= 2 else "", cols=cols, cards=cards, views=data.replace("</", "<\\/"),
        headline=html.escape(fill(n.get("headline", spec["title"]), vals)),
        standfirst=html.escape(fill(n.get("standfirst", ""), vals)),
        story=story_html(spec, n, found, built, vals, out), about=about_html(spec, found, log),
        footer=f"Built {date.today():%d %B %Y}.")
    (out / "index.html").write_text(page, encoding="utf-8")

    size = (out / "index.html").stat().st_size / 1e6
    told = sum(1 for s in n["sections"] if s.get("chart") in built)
    print(f"Page written to {out / 'index.html'} ({size:.1f} MB): dashboard with {len(ids)} charts and "
          f"{len(views)} view(s){' for ' + f['label'] if f and len(views) > 1 else ''}, then the story with {told} charts.")
    if scope:
        print("Story scope (from the filter defaults): " + "; ".join(scope))
    print(f"Facts for the story text: {out / 'facts.json'} ({len(vals)} placeholders, e.g. "
          + ", ".join("{%s.%s}" % k for k in list(vals)[:6]) + ")")
    if not a.narrative:
        print("The story text is a draft made of the automatic captions. Write narrative.json "
              "(see references/story.md) and run again with --narrative narrative.json.")
    print(f'Check it:  "{sys.executable}" "{Path(__file__).parent / "check_page.py"}" "{out}"')


if __name__ == "__main__":
    run_logged(main)
