"""Interactive dashboard made by the dashboard-builder skill.

Run:  python -m streamlit run app.py --server.headless true   (with the Python that has the packages)
Everything it needs sits next to this file: spec.json (what to show), data.parquet (the cleaned
data), cleaning_log.json, and charts.py / facts.py / theme.py. It makes no network calls.
The overview fits one screen: KPI cards, then the charts in a grid of equal boxes.
"""
import inspect
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import charts  # noqa: E402
import facts  # noqa: E402

SPEC = json.loads((HERE / "spec.json").read_text(encoding="utf-8"))


def call(fn, *args, **options):
    """Call a Streamlit function with only the options this Streamlit version knows (older ones lack some)."""
    params = inspect.signature(fn).parameters
    if not any(p.kind is p.VAR_KEYWORD for p in params.values()):
        options = {k: v for k, v in options.items() if k in params}
    return fn(*args, **options)


def text(value):
    """Data text shown as typed: no Markdown, no LaTeX, no HTML."""
    return charts.md_escape(value)


@st.cache_data
def load_data():
    return pd.read_parquet(HERE / "data.parquet")


st.set_page_config(page_title=SPEC["title"], layout="wide")
# our own fixed CSS (no data in it): tighter spacing so the overview fits one screen
st.markdown("""<style>
.block-container, [data-testid="stMainBlockContainer"] { padding-top: 3rem; padding-bottom: 0.6rem; max-width: 100%; }
h1 { font-size: 1.7rem !important; padding: 0 0 0.2rem 0 !important; }
[data-testid="stMetricValue"] { font-size: 1.45rem; }
[data-testid="stCaptionContainer"] p { margin-bottom: 0; line-height: 1.3; }
div[data-testid="stVerticalBlock"] { gap: 0.45rem; }
</style>""", unsafe_allow_html=True)

df = load_data()
st.title(SPEC["title"])
if SPEC.get("subtitle"):
    st.caption(SPEC["subtitle"])

# ---- filters --------------------------------------------------------------
view = df
with st.sidebar:
    st.header("Filters")
    for i, f in enumerate(SPEC.get("filters", [])):
        col, kind, name = f["column"], f["type"], f["label"]
        s = df[col]
        if kind in ("multiselect", "select"):
            options = sorted(s.dropna().astype(str).unique().tolist())
            if kind == "multiselect":
                default = [v for v in f.get("default", []) if v in options]
                chosen = call(st.multiselect, name, options, default=default, key=f"f{i}", placeholder="All")
                if chosen:
                    view = view[view[col].astype(str).isin(chosen)]
            elif options:
                top = s.dropna().astype(str).value_counts().index[0]
                pick = f.get("default") if f.get("default") in options else top
                choice = st.selectbox(name, options, index=options.index(pick), key=f"f{i}")
                view = view[view[col].astype(str) == choice]
        elif kind == "date_range" and s.notna().any():
            lo, hi = s.min().date(), s.max().date()
            if lo < hi:
                a, b = st.slider(name, min_value=lo, max_value=hi, value=(lo, hi), format="MMM YYYY", key=f"f{i}")
                view = view[(view[col] >= pd.Timestamp(a)) & (view[col] < pd.Timestamp(b) + pd.Timedelta(days=1))]
        elif kind == "range" and s.notna().any():
            lo, hi = float(s.min()), float(s.max())
            if lo < hi:
                a, b = st.slider(name, min_value=lo, max_value=hi, value=(lo, hi), key=f"f{i}")
                view = view[view[col].between(a, b)]
    st.caption(f"{len(view):,} of {len(df):,} rows")

if view.empty:
    st.warning("No rows match these filters. Widen the filters to see the charts.")
    st.stop()

tab_dash, tab_data = st.tabs(["Dashboard", "Data and cleaning"])

with tab_dash:
    # ---- KPI cards --------------------------------------------------------
    kpis = SPEC.get("kpis", [])
    metric_options = inspect.signature(st.metric).parameters
    if kpis:
        for box, k in zip(st.columns(len(kpis)), kpis):
            extra = {"border": True}
            if "chart_data" in metric_options:          # small trend line on newer Streamlit
                trend = facts.kpi_trend(view, k, SPEC.get("date"))
                if trend and max(trend) != min(trend):
                    extra.update(chart_data=trend, chart_type="area")
            call(box.metric, k["label"], facts.kpi_text(view, k), help=k.get("help"), **extra)

    # ---- charts: a grid of equal boxes; 3 per row from 5 charts up ---------
    items = SPEC["charts"]
    per_row = 1 if len(items) == 1 else 3 if len(items) >= 5 else 2
    widths, rows = charts.grid(items, per_row)
    height = int(SPEC.get("chart_height") or (420 if len(rows) == 1 else 240))
    # charts must fill their column: newer Streamlit does that by default (width="stretch"),
    # older versions (before about 1.35) need use_container_width=True
    fill = {} if "width" in inspect.signature(st.plotly_chart).parameters else {"use_container_width": True}
    for row in rows:
        used = sum(widths[i] for i in row)
        cells = call(st.columns, [widths[i] for i in row] + ([per_row - used] if used < per_row else []), gap="small")
        for ch, cell in zip([items[i] for i in row], cells):
            with cell:
                st.markdown(f"**{text(ch['title'])}**")
                try:
                    fig, table, note = charts.build(ch, view, height=height)
                except charts.NoData:
                    st.info("No data for this chart with the current filters.")
                    continue
                call(st.plotly_chart, fig, theme=None, key=f"chart_{ch['id']}", config={"displaylogo": False}, **fill)
                words = " ".join(w for w in (facts.caption(ch, facts.chart_facts(ch, table)), note) if w)
                if words:
                    st.caption(text(words))

with tab_data:
    st.subheader("Data after cleaning")
    st.caption(f"{len(view):,} rows match the current filters (first 5,000 shown).")
    call(st.dataframe, view.head(5000), hide_index=True)
    if len(view) <= 200_000:   # shortcut: very large downloads are skipped to keep the page fast
        st.download_button("Download these rows (CSV)", view.to_csv(index=False).encode("utf-8"),
                           file_name="filtered_data.csv", mime="text/csv")
    log_file = HERE / "cleaning_log.json"
    if log_file.exists():
        log = json.loads(log_file.read_text(encoding="utf-8"))
        st.subheader("Cleaning steps")
        st.caption(text(f"{log['rows_in']:,} rows × {log['columns_in']} columns in the original file; "
                        f"{log['rows_out']:,} rows × {log['columns_out']} columns after cleaning. "
                        "The original file was not changed."))
        if log["steps"]:
            call(st.dataframe, pd.DataFrame(log["steps"]), hide_index=True)
        if log.get("missing_after"):
            st.caption(text("Empty cells left: " + ", ".join(f"{c} {n:,}" for c, n in log["missing_after"].items())))
    if SPEC.get("source"):
        st.caption(text(f"Source: {SPEC['source']}"))
