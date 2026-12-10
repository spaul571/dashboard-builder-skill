"""Chart builders shared by the dashboard (app.py) and the one-page website (build_page.py).

build(chart, df) returns (figure, table, note): a Plotly figure, the table drawn in it,
and a short note about rows left out. Text from the data is used as plain labels only.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd
import plotly.graph_objects as go

import theme as T

CHART_TYPES = {
    "line": "trend over time: x = date column, y = number (or count rows)",
    "bar": "compare categories: x = category, y = number",
    "top_n": "top N categories as horizontal bars: x = category, y = number, n",
    "stacked_bar": "parts of a whole: x = date or category, color = part, y = number; normalize for %",
    "histogram": "distribution of one number column: x",
    "box": "spread of a number column y, by category x",
    "scatter": "relation of two number columns: x, y",
    "heatmap": "a number by two categories: x (category or date), y (category), value",
    "calendar": "month × year grid of a date column x (seasonal pattern), value",
}
AGGS = ("sum", "mean", "median", "min", "max", "count", "nunique", "share")
NUMERIC_AGGS = ("sum", "mean", "median", "min", "max")
AGG_WORD = {"sum": "Total", "mean": "Average", "median": "Median", "min": "Lowest", "max": "Highest"}
FREQS = {"day": "D", "week": "W", "month": "M", "quarter": "Q", "year": "Y"}
FILTER_TYPES = ("multiselect", "select", "date_range", "range")
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SERIES = 8          # most lines or stack parts shown; the rest become "Other"
MINUS = "−"


class NoData(Exception):
    """No rows are left for a chart (for example after filtering)."""


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def kind(s):
    if pd.api.types.is_datetime64_any_dtype(s):
        return "date"
    if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
        return "number"
    return "category"


def label(v):
    """Data text as a plain chart label: no HTML tags."""
    return str(v).replace("<", "‹").replace(">", "›")


def md_escape(text):
    """Escape Markdown (and $ for LaTeX) so data text shows as typed in Streamlit."""
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|<>~$])", r"\\\1", str(text))


def fmt(v, unit=None, signed=False, nd=None):
    """1234567 -> '1.23M', 0.456 -> '0.46'; '%' sticks to the number, other units follow it.
    nd fixes the number of decimals (used to keep one chart's labels alike)."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        return "n/a"
    if not np.isfinite(v):
        return "n/a"
    a = abs(v)
    if nd is not None and a < 1e6:
        s = f"{v:,.{nd}f}"
    elif unit == "%":
        s = f"{v:,.0f}" if a >= 100 else f"{v:,.1f}"
    elif a >= 1e9:
        s = f"{v / 1e9:,.{1 if a >= 1e10 else 2}f}B"
    elif a >= 1e6:
        s = f"{v / 1e6:,.{1 if a >= 1e7 else 2}f}M"
    elif a >= 100 or v.is_integer():
        s = f"{v:,.0f}"
    elif a >= 10:
        s = f"{v:,.1f}"
    else:
        s = f"{v:,.2f}"
    s = ("+" + s if signed and v > 0 else s).replace("-", MINUS)
    return s + "%" if unit == "%" else f"{s} {unit}" if unit else s


def d3(values):
    """d3 number format for hover text, from the size of the values."""
    a = np.nanmax(np.abs(np.asarray(values, dtype=float))) if len(values) else 0
    return ",.0f" if a >= 100 else ",.1f" if a >= 10 else ",.2f"


def value_unit(ch):
    if ch.get("agg") == "share" or ch.get("normalize"):
        return "%"
    return ch.get("unit")


def period_label(ts, freq):
    ts = pd.Timestamp(ts)
    return {"day": f"{ts:%d %b %Y}", "week": f"week of {ts:%d %b %Y}", "month": f"{ts:%b %Y}",
            "quarter": f"{ts.year} Q{ts.quarter}", "year": f"{ts.year}"}[freq]


def isin(s, values):
    values = values if isinstance(values, list) else [values]
    if kind(s) == "number":
        return s.isin(pd.to_numeric(pd.Series(values, dtype=object), errors="coerce").dropna())
    if kind(s) == "date":
        return s.isin(pd.to_datetime(pd.Series(values, dtype=object), errors="coerce").dropna())
    return s.astype("string").isin([str(v) for v in values]).fillna(False).astype(bool)


def mask(df, cond):
    """Rows meeting a condition {"column", "in" | "not_in" | "min" | "max"}, or a list of them (all must hold)."""
    m = pd.Series(True, index=df.index)
    for c in (cond if isinstance(cond, list) else [cond] if cond else []):
        s = df[c["column"]]
        cast = pd.Timestamp if kind(s) == "date" else float
        if "in" in c:
            m &= isin(s, c["in"])
        if "not_in" in c:
            m &= ~isin(s, c["not_in"])
        if "min" in c:
            m &= (s >= cast(c["min"])).fillna(False).astype(bool)
        if "max" in c:
            m &= (s <= cast(c["max"])).fillna(False).astype(bool)
    return m.astype(bool)


def aggregate(d, keys, agg, measure=None, of=None):
    """One value per group of keys: sum, mean, median, min, max, count, nunique or share (%)."""
    if agg == "share":
        w = pd.to_numeric(d[measure], errors="coerce") if measure else pd.Series(1.0, index=d.index)
        tmp = d[keys].assign(_num=w.where(mask(d, of), 0.0), _den=w)
        g = tmp.groupby(keys, observed=True, sort=False)[["_num", "_den"]].sum()
        return (100 * g["_num"] / g["_den"].where(g["_den"] != 0)).rename("value")
    g = d.groupby(keys, observed=True, sort=False)
    if agg == "count":
        return g.size().astype(float).rename("value")
    if agg == "nunique":
        return g[measure].nunique().astype(float).rename("value")
    return g[measure].agg(agg).astype(float).rename("value")


def prepare(df, ch, cats=(), needed=()):
    """Apply the chart's row filter; show missing categories as '(missing)'; drop rows missing needed values."""
    d = df[mask(df, ch.get("where"))].copy()
    notes = []
    for c in filter(None, cats):
        if d[c].isna().any():
            d[c] = d[c].astype("string").fillna("(missing)")
    need = [c for c in dict.fromkeys(needed) if c]
    if need and len(d):
        bad = d[need].isna().any(axis=1)
        if bad.any():
            notes.append(f"{int(bad.sum()):,} rows without {' or '.join(need)} are left out.")
            d = d[~bad]
    if d.empty:
        raise NoData(ch.get("title", ""))
    return d, notes


def limit_parts(d, col, measure):
    """Keep the biggest SERIES-1 groups of col; fold the rest into 'Other'."""
    d[col] = d[col].astype("string").map(label)
    if d[col].nunique() <= SERIES:
        return d
    size = d.groupby(col, observed=True)[measure].sum() if measure else d[col].value_counts()
    top = size.sort_values(ascending=False).index[: SERIES - 1]
    d[col] = d[col].where(d[col].isin(top), "Other")
    return d


def colors_for(names):
    out, i = {}, 0
    for n in names:
        if n == "Other":
            out[n] = T.OTHER
        else:
            out[n] = T.CAT[i % len(T.CAT)]
            i += 1
    return out


def default_view(df, spec):
    """Rows a reader sees before touching any filter: one value per 'select' filter (its default, else
    the most frequent), and the defaults of 'multiselect' filters. Returns (rows, scope descriptions)."""
    d, scope = df, []
    for f in spec.get("filters", []):
        col = f["column"]
        if f["type"] == "select":
            values = d[col].dropna().astype(str)
            if values.empty:
                continue
            pick = f.get("default") if f.get("default") in set(values) else values.value_counts().index[0]
            d = d[d[col].astype(str) == pick]
            scope.append(f"{f.get('label', col)}: {pick}")
        elif f["type"] == "multiselect" and f.get("default"):
            chosen = [str(v) for v in f["default"]]
            d = d[d[col].astype(str).isin(chosen)]
            scope.append(f"{f.get('label', col)}: {', '.join(chosen)}")
    return d, scope


def numeric_measure(ch):
    return ch.get("y") if ch.get("agg") in NUMERIC_AGGS or ch.get("agg") == "share" else None


# ---------------------------------------------------------------------------
# spec: defaults and checks
# ---------------------------------------------------------------------------
def value_label(ch):
    agg, y = ch.get("agg"), ch.get("value") if ch.get("type") in ("heatmap", "calendar") else ch.get("y")
    if ch.get("type") in ("histogram",):
        return "Number of rows"
    if ch.get("type") in ("box", "scatter"):
        text = str(y)
    elif agg == "count":
        text = "Number of rows"
    elif agg == "nunique":
        text = f"Number of different {y}"
    elif agg == "share":
        text = f"Share of {y}" if y else "Share of rows"
    else:
        text = f"{AGG_WORD.get(agg, agg)} {y}"
    if ch.get("normalize"):
        text = f"Share of {text[0].lower() + text[1:]}"
    unit = value_unit(ch) if ch.get("type") not in ("box", "scatter") else ch.get("unit")
    return f"{text} ({unit})" if unit else text


def normalize_spec(spec, df):
    """Fill in defaults (ids, aggregation, labels, titles) so the spec is explicit."""
    spec = dict(spec)
    spec.setdefault("title", "Dashboard")
    out, used = [], set()
    for i, ch in enumerate(spec.get("charts", [])):
        ch = dict(ch)
        t = ch.get("type")
        cid = re.sub(r"[^a-z0-9_]+", "_", str(ch.get("id") or f"{t}_{i + 1}").lower()).strip("_") or f"chart_{i + 1}"
        while cid in used:
            cid += "_2"
        used.add(cid)
        ch["id"] = cid
        measure = ch.get("value") if t in ("heatmap", "calendar") else ch.get("y")
        if "agg" not in ch:
            numeric = measure in df.columns and kind(df[measure]) == "number"
            ch["agg"] = "sum" if numeric and t not in ("box", "scatter", "histogram") else "count"
        x = ch.get("x")
        if x in df.columns and kind(df[x]) == "date" and t in ("line", "stacked_bar", "heatmap"):
            ch.setdefault("freq", "month")
        if t == "top_n":
            ch.setdefault("n", 10)
        if t == "bar":
            ch.setdefault("n", 15)
        ch.setdefault("y_label", value_label(ch))
        if t == "histogram" and ch.get("unit"):
            ch.setdefault("x_label", f"{x} ({ch['unit']})")
        if t == "scatter" and ch.get("x_unit"):
            ch.setdefault("x_label", f"{x} ({ch['x_unit']})")
        ch.setdefault("x_label", ch.get("freq", "").capitalize() if ch.get("freq") else str(x or ""))
        if t == "calendar":
            ch.setdefault("title", f"{ch['y_label']} by month and year")
        elif t == "line":
            ch.setdefault("title", f"{ch['y_label']} over time")
        elif t in ("histogram",):
            ch.setdefault("title", f"Distribution of {x}")
        elif t == "scatter":
            ch.setdefault("title", f"{ch.get('y')} against {x}")
        else:
            ch.setdefault("title", f"{ch['y_label']} by {x}")
        out.append(ch)
    spec["charts"] = out
    kpis, seen = [], set()
    for i, k in enumerate(spec.get("kpis", [])):
        k = dict(k)
        k.setdefault("agg", "sum" if k.get("column") else "count")
        k.setdefault("label", f"{AGG_WORD.get(k['agg'], k['agg']).capitalize()} {k.get('column') or 'rows'}")
        kid = re.sub(r"[^a-z0-9_]+", "_", str(k.get("id") or k["label"]).lower()).strip("_") or f"kpi_{i + 1}"
        while kid in seen:
            kid += "_2"
        seen.add(kid)
        k["id"] = kid
        kpis.append(k)
    spec["kpis"] = kpis
    spec["filters"] = [dict(f, label=f.get("label") or str(f.get("column"))) for f in spec.get("filters", [])]
    return spec


LEVEL_AGGS = ("mean", "median", "min", "max")


def mixing(spec, df):
    """Warnings for averages taken across groups whose typical levels differ a lot (for example the mean
    price of beef and firewood together). Judged on the rows the dashboard shows first."""
    dv = default_view(df, spec)[0]
    if dv.empty:
        return []
    cats = [c for c in dv.columns if kind(dv[c]) == "category" and 2 <= dv[c].nunique() <= 300]
    spread, out = {}, []

    def levels(measure, c):
        if (measure, c) not in spread:
            g = dv.groupby(c, observed=True)[measure].agg(["median", "count"])
            g = g[(g["count"] >= 5) & (g["median"] > 0)]["median"]
            spread[(measure, c)] = (float(g.min()), float(g.max())) if len(g) >= 2 else (1.0, 1.0)
        return spread[(measure, c)]

    def check(owner, measure, agg, keys, where):
        if agg not in LEVEL_AGGS or measure not in dv.columns or kind(dv[measure]) != "number":
            return
        keys = [k for k in keys if k in dv.columns]
        one = {c["column"] for c in (where if isinstance(where, list) else [where] if where else [])
               if isinstance(c, dict) and len(c.get("in", [])) == 1}
        worst = None
        for c in cats:
            if c in keys or c in one or (keys and dv.groupby(keys, observed=True)[c].nunique().max() <= 1):
                continue    # the chart shows c, or c has one value within each group it shows
            lo, hi = levels(measure, c)
            if hi / lo >= 5 and (worst is None or hi / lo > worst[0]):
                worst = (hi / lo, c, lo, hi)
        if worst:
            _, c, lo, hi = worst
            out.append(f"{owner} takes the {agg} of '{measure}' across '{c}' values whose typical levels differ a lot "
                       f"(medians {fmt(lo)} to {fmt(hi)}), so the result mixes different things. Make '{c}' a select "
                       f"filter (one value at a time), or show '{c}' on the chart's x axis.")

    for ch in spec.get("charts", []):
        t = ch.get("type")
        if t in ("box", "scatter", "histogram"):
            continue    # these charts show the spread itself
        measure = ch.get("value") if t in ("heatmap", "calendar") else ch.get("y")
        keys = [ch.get("x"), ch.get("color")] + ([ch.get("y")] if t == "heatmap" else [])
        check(f"chart '{ch['id']}'", measure, ch.get("agg"), [k for k in keys if k], ch.get("where"))
    for k in spec.get("kpis", []):
        check(f"KPI '{k['label']}'", k.get("column"), k.get("agg"), [], k.get("where"))
    return out


def validate(spec, df):
    """Return (errors, warnings) for a normalized spec, naming the columns that do exist."""
    errors, warnings = [], []
    names = ", ".join(map(repr, list(df.columns)[:40]))

    def col(name, field, owner, want=None):
        if not name:
            errors.append(f"{owner}: '{field}' is missing")
            return False
        if name not in df.columns:
            errors.append(f"{owner}: column {name!r} ({field}) not found. Columns: {names}")
            return False
        k = kind(df[name])
        if want and k not in want:
            errors.append(f"{owner}: {field} {name!r} is a {k} column, but it must be {' or '.join(want)}")
            return False
        return True

    def conditions(cond, owner):
        for c in (cond if isinstance(cond, list) else [cond] if cond else []):
            if not isinstance(c, dict) or not col(c.get("column"), "condition column", owner):
                continue
            if not any(k in c for k in ("in", "not_in", "min", "max")):
                errors.append(f"{owner}: a condition needs in, not_in, min or max")

    if not spec.get("charts"):
        errors.append("the spec has no charts")
    for ch in spec.get("charts", []):
        owner, t, agg = f"chart '{ch['id']}'", ch.get("type"), ch.get("agg")
        if t not in CHART_TYPES:
            errors.append(f"{owner}: unknown type {t!r}. Types: {', '.join(CHART_TYPES)}")
            continue
        if agg not in AGGS:
            errors.append(f"{owner}: unknown agg {agg!r}. Use one of {', '.join(AGGS)}")
        measure = ch.get("value") if t in ("heatmap", "calendar") else ch.get("y")
        field = "value" if t in ("heatmap", "calendar") else "y"
        if t in ("box", "scatter"):
            col(ch.get("y"), "y", owner, ["number"])
        elif t != "histogram" and (agg in NUMERIC_AGGS or (agg == "share" and measure)):
            col(measure, field, owner, ["number"])
        elif t != "histogram" and measure:
            col(measure, field, owner)
        if agg == "share":
            if not ch.get("of"):
                errors.append(f"{owner}: agg 'share' needs 'of', a condition such as "
                              '{"column": "status", "in": ["NPL"]}')
            conditions(ch.get("of"), owner)
        x = ch.get("x")
        if t == "line":
            col(x, "x", owner, ["date", "number"])
        elif t in ("bar", "top_n"):
            col(x, "x", owner)
        elif t == "stacked_bar":
            col(x, "x", owner)
            col(ch.get("color"), "color", owner, ["category", "number"])
        elif t in ("histogram", "scatter"):
            col(x, "x", owner, ["number"])
        elif t == "box":
            if x:
                col(x, "x", owner)
        elif t == "heatmap":
            col(x, "x", owner)
            col(ch.get("y"), "y", owner, ["category", "number"])
        elif t == "calendar":
            col(x, "x", owner, ["date"])
        if ch.get("color") and t in ("line", "scatter"):
            col(ch["color"], "color", owner)
        if ch.get("freq") and ch["freq"] not in FREQS:
            errors.append(f"{owner}: freq must be one of {', '.join(FREQS)}")
        if "n" in ch and (not isinstance(ch["n"], int) or ch["n"] < 1):
            errors.append(f"{owner}: n must be a whole number above 0")
        conditions(ch.get("where"), owner)
    for f in spec.get("filters", []):
        owner, ft = f"filter on {f.get('column')!r}", f.get("type")
        if ft not in FILTER_TYPES:
            errors.append(f"{owner}: type must be one of {', '.join(FILTER_TYPES)}")
            continue
        want = {"date_range": ["date"], "range": ["number"]}.get(ft)
        if col(f.get("column"), "column", owner, want) and ft in ("multiselect", "select"):
            if df[f["column"]].nunique() > 300:
                errors.append(f"{owner}: {df[f['column']].nunique():,} different values is too many for a list; "
                              "pick a column with fewer values")
    for k in spec.get("kpis", []):
        owner = f"KPI '{k['label']}'"
        if k["agg"] not in AGGS:
            errors.append(f"{owner}: unknown agg {k['agg']!r}")
        elif k["agg"] in NUMERIC_AGGS:
            col(k.get("column"), "column", owner, ["number"])
        elif k.get("column"):
            col(k["column"], "column", owner)
        if k["agg"] == "share":
            if not k.get("of"):
                errors.append(f"{owner}: agg 'share' needs 'of'")
            conditions(k.get("of"), owner)
        conditions(k.get("where"), owner)
    if spec.get("date"):
        col(spec["date"], "date", "spec", ["date"])
    if len({c.get("type") for c in spec.get("charts", [])}) < 3:
        warnings.append("fewer than 3 chart types; a dashboard should use at least 3")
    if not spec.get("filters"):
        warnings.append("no filters; add at least 1")
    if not spec.get("kpis"):
        warnings.append("no KPI cards; add 2 to 4")
    if not errors:
        warnings += mixing(spec, df)
    return errors, warnings


# ---------------------------------------------------------------------------
# chart builders
# ---------------------------------------------------------------------------
def _events(fig, ch):
    for e in ch.get("events", []):
        x = pd.Timestamp(e["date"])
        fig.add_shape(type="line", x0=x, x1=x, y0=0, y1=1, yref="paper", line=dict(color=T.MUTED, width=1, dash="dot"))
        fig.add_annotation(x=x, y=1, yref="paper", text=label(e.get("label", "")), showarrow=False, xanchor="left",
                           yanchor="bottom", font=dict(size=11, color=T.INK2))


def line(ch, df):
    x, y, color, freq = ch["x"], numeric_measure(ch), ch.get("color"), ch.get("freq", "month")
    d, notes = prepare(df, ch, cats=[color], needed=[x, y])
    is_date = kind(d[x]) == "date"
    d["_x"] = d[x].dt.to_period(FREQS[freq]).dt.to_timestamp() if is_date else d[x]
    if color:
        d = limit_parts(d, color, y)
    keys = ["_x"] + ([color] if color else [])
    t = aggregate(d, keys, ch["agg"], ch.get("y"), ch.get("of")).reset_index().rename(
        columns={"_x": "x", color: "series"} if color else {"_x": "x"})
    full = (pd.period_range(t["x"].min(), t["x"].max(), freq=FREQS[freq]).to_timestamp() if is_date
            else pd.Index(sorted(t["x"].unique())))
    gaps = len(full) - t["x"].nunique()
    if gaps and is_date:
        notes.append(f"{gaps} {freq}s without data are shown as gaps.")
    fig, unit = go.Figure(), value_unit(ch)
    groups = list(t.groupby("series", sort=False)) if color else [(ch["y_label"], t)]
    order = sorted(groups, key=lambda g: (g[0] == "Other", -g[1]["value"].sum()))
    palette = colors_for([n for n, _ in order])
    vf = d3(t["value"])
    for name, part in order:
        s = part.set_index("x")["value"].reindex(full)
        text = [period_label(v, freq) for v in full] if is_date else [str(v) for v in full]
        fig.add_trace(go.Scatter(   # markers whenever there are gaps, so lone months stay visible
            x=full, y=s.values, name=str(name), mode="lines+markers" if len(full) <= 36 or gaps else "lines",
            connectgaps=False, line=dict(width=2.2, color=palette[name]), marker=dict(size=5), customdata=text,
            hovertemplate=f"%{{customdata}}<br>%{{y:{vf}}}{' ' + unit if unit and unit != '%' else unit or ''}"
                          f"<extra>{label(name) if color else ''}</extra>"))
    if ch.get("ma") and not color:
        s = t.set_index("x")["value"].reindex(full).rolling(int(ch["ma"]), min_periods=1).mean()
        fig.add_trace(go.Scatter(x=full, y=s.values, name=f"{ch['ma']}-{freq} average", mode="lines",
                                 line=dict(width=1.6, color=T.CAT[1], dash="dash"), hoverinfo="skip"))
    _events(fig, ch)
    fig.update_layout(T.layout(showlegend=bool(color or ch.get("ma")),
                               xaxis=dict(title=dict(text=ch["x_label"])),
                               yaxis=dict(title=dict(text=ch["y_label"]), rangemode="tozero" if ch.get("zero") else "normal")))
    if is_date:
        t["period"] = [period_label(v, freq) for v in t["x"]]
    return fig, t, " ".join(notes)


def bar(ch, df):
    x, y = ch["x"], numeric_measure(ch)
    d, notes = prepare(df, ch, cats=[x], needed=[y])
    t = aggregate(d, [x], ch["agg"], ch.get("y"), ch.get("of")).reset_index().rename(columns={x: "x"}).dropna(subset=["value"])
    total = float(t["value"].sum())
    if kind(d[x]) in ("number", "date") or ch.get("sort") == "none":
        t = t.sort_values("x")
    else:
        t = t.sort_values("value", ascending=ch.get("sort") == "asc")
    low = t.loc[t["value"].idxmin()] if len(t) else None
    shown = int(ch.get("n") or len(t))
    if len(t) > shown:
        notes.append(f"Showing {'the top ' if ch.get('sort', 'desc') == 'desc' else ''}{shown} of {len(t)}.")
        t = t.head(shown)
    t["x"] = t["x"].map(label) if kind(t["x"]) != "date" else t["x"].dt.strftime("%Y-%m-%d")
    unit = value_unit(ch)
    names = t["x"].astype(str)
    horizontal = ch["type"] == "top_n" or len(t) > 6 or names.str.len().max() > 14
    room = [0, float(t["value"].max()) * (1.25 if horizontal else 1.12)] if (t["value"] >= 0).all() and t["value"].max() > 0 else None
    top = float(t["value"].abs().max()) if len(t) else 0
    nd = 0 if top >= 100 or (t["value"] % 1 == 0).all() else 1 if top >= 10 else 2
    text = [fmt(v, unit, nd=nd) for v in t["value"]]
    hover = "%{customdata}<extra></extra>"
    custom = [f"{n}: {v}" for n, v in zip(names, text)]
    if horizontal:
        bar_ = go.Bar(y=names[::-1], x=t["value"][::-1], orientation="h", text=text[::-1], customdata=custom[::-1])
        height = max(260, 30 * len(t) + 70)
        axes = dict(xaxis=dict(title=dict(text=ch["y_label"]), showgrid=True, range=room),
                    yaxis=dict(title=dict(text=ch["x_label"]), showgrid=False, type="category"))
    else:
        bar_ = go.Bar(x=names, y=t["value"], text=text, customdata=custom)
        height = 380
        axes = dict(xaxis=dict(title=dict(text=ch["x_label"]), type="category"),
                    yaxis=dict(title=dict(text=ch["y_label"]), range=room))
    bar_.update(marker_color=T.CAT[0], textposition="outside", cliponaxis=False, hovertemplate=hover,
                textfont=dict(size=11, color=T.INK2))
    fig = go.Figure(bar_)
    fig.update_layout(T.layout(height=height, showlegend=False, **axes))
    t.attrs["total"] = total
    if low is not None:
        t.attrs["lowest"] = (label(low["x"]), float(low["value"]))
    return fig, t, " ".join(notes)


def stacked_bar(ch, df):
    x, color, y, freq = ch["x"], ch["color"], numeric_measure(ch), ch.get("freq", "month")
    d, notes = prepare(df, ch, cats=[color] + ([] if kind(df[x]) == "date" else [x]), needed=[x, y])
    is_date = kind(d[x]) == "date"
    d["_x"] = d[x].dt.to_period(FREQS[freq]).dt.to_timestamp() if is_date else d[x].astype("string").map(label)
    d = limit_parts(d, color, y)
    t = aggregate(d, ["_x", color], ch["agg"], ch.get("y"), ch.get("of")).reset_index().rename(
        columns={"_x": "x", color: "series"})
    t["raw"] = t["value"]
    if ch.get("normalize"):
        t["value"] = 100 * t["value"] / t.groupby("x")["value"].transform("sum")
    if is_date:
        t = t.sort_values("x")
        xs = sorted(t["x"].unique())
    else:
        xs = t.groupby("x")["raw"].sum().sort_values(ascending=False).index.tolist()[:20]
        t = t[t["x"].isin(xs)]
    parts = t.groupby("series")["raw"].sum().sort_values(ascending=False).index.tolist()
    parts = [p for p in parts if p != "Other"] + (["Other"] if "Other" in parts else [])
    palette, unit = colors_for(parts), value_unit(ch)
    names = [period_label(v, freq) for v in xs] if is_date else [str(v) for v in xs]
    as_dates = is_date and len(xs) > 24          # few periods: one labelled bar each
    fig = go.Figure()
    for p in parts:
        part = t[t["series"] == p].set_index("x").reindex(xs)
        fig.add_trace(go.Bar(x=xs if as_dates else names, y=part["value"].values, name=str(p), marker_color=palette[p],
                             customdata=[f"{n} · {label(p)}: {fmt(v, unit)}" for n, v in zip(names, part["value"])],
                             hovertemplate="%{customdata}<extra></extra>"))
    fig.update_layout(T.layout(barmode="stack", bargap=0.15, legend=dict(traceorder="normal"),
                               xaxis=dict(title=dict(text=ch["x_label"]), type="date" if as_dates else "category"),
                               yaxis=dict(title=dict(text=ch["y_label"]))))
    if is_date:
        t["period"] = [period_label(v, freq) for v in t["x"]]
    return fig, t, " ".join(notes)


def histogram(ch, df):
    x = ch["x"]
    d, notes = prepare(df, ch, needed=[x])
    v = d[x].astype(float)
    counts, edges = np.histogram(v, bins=min(int(ch.get("bins", 30)), max(5, v.nunique())))
    t = pd.DataFrame({"bin_start": edges[:-1], "bin_end": edges[1:], "count": counts})
    q1, med, q3 = v.quantile([0.25, 0.5, 0.75])
    t.attrs.update(n=len(v), mean=float(v.mean()), median=float(med), q1=float(q1), q3=float(q3),
                   outliers=int(((v < q1 - 1.5 * (q3 - q1)) | (v > q3 + 1.5 * (q3 - q1))).sum()))
    unit = ch.get("unit")
    fig = go.Figure(go.Bar(x=(edges[:-1] + edges[1:]) / 2, y=counts, width=np.diff(edges) * 0.95, marker_color=T.CAT[0],
                           customdata=[f"{fmt(a, unit)} to {fmt(b, unit)}: {c:,} rows" for a, b, c in zip(edges[:-1], edges[1:], counts)],
                           hovertemplate="%{customdata}<extra></extra>"))
    fig.add_shape(type="line", x0=med, x1=med, y0=0, y1=1, yref="paper", line=dict(color=T.INK2, width=1, dash="dot"))
    fig.add_annotation(x=med, y=1, yref="paper", text=f"median {fmt(med, unit)}", showarrow=False, xanchor="left",
                       yanchor="bottom", font=dict(size=11, color=T.INK2))
    fig.update_layout(T.layout(showlegend=False, bargap=0, xaxis=dict(title=dict(text=ch["x_label"])),
                               yaxis=dict(title=dict(text=ch["y_label"]))))
    return fig, t, " ".join(notes)


def box(ch, df):
    y, x = ch["y"], ch.get("x")
    d, notes = prepare(df, ch, cats=[x], needed=[y])
    groups = (d[x].astype("string").map(label) if x else pd.Series(str(y), index=d.index)).rename("x")
    top = groups.value_counts().index[:15]
    if groups.nunique() > 15:
        notes.append(f"Showing the 15 largest of {groups.nunique()} groups.")
    rows = []
    for g in top:
        v = d.loc[groups == g, y].astype(float)
        q1, med, q3 = v.quantile([0.25, 0.5, 0.75])
        iqr = q3 - q1
        rows.append(dict(x=g, n=len(v), q1=q1, median=med, q3=q3, mean=v.mean(),
                         lower=v[v >= q1 - 1.5 * iqr].min(), upper=v[v <= q3 + 1.5 * iqr].max()))
    t = pd.DataFrame(rows).sort_values("median", ascending=False)
    fig = go.Figure()
    for r in t.itertuples():
        fig.add_trace(go.Box(name=str(r.x), q1=[r.q1], median=[r.median], q3=[r.q3], lowerfence=[r.lower],
                             upperfence=[r.upper], mean=[r.mean], marker_color=T.CAT[0], line=dict(width=1.5),
                             fillcolor="rgba(42,120,214,0.18)", x=[str(r.x)]))
    fig.update_layout(T.layout(showlegend=False, xaxis=dict(title=dict(text=ch["x_label"] if x else ""), type="category"),
                               yaxis=dict(title=dict(text=ch["y_label"]))))
    return fig, t, " ".join(notes)


def scatter(ch, df):
    x, y, color = ch["x"], ch["y"], ch.get("color")
    d, notes = prepare(df, ch, cats=[color], needed=[x, y])
    r = float(d[x].astype(float).corr(d[y].astype(float))) if len(d) > 2 else float("nan")
    slope, icept = np.polyfit(d[x].astype(float), d[y].astype(float), 1) if len(d) > 2 and d[x].nunique() > 1 else (np.nan, np.nan)
    n = len(d)
    if n > 5000:
        d = d.sample(5000, random_state=1)
        notes.append(f"5,000 of {n:,} rows shown.")
    if color:
        d = limit_parts(d, color, None)
    fig = go.Figure()
    groups = list(d.groupby(color, sort=False)) if color else [("rows", d)]
    palette = colors_for([g for g, _ in groups])
    for name, part in groups:
        fig.add_trace(go.Scatter(x=part[x], y=part[y], mode="markers", name=str(name),
                                 marker=dict(size=6, color=palette[name], opacity=0.6),
                                 hovertemplate=f"{label(x)}: %{{x:,}}<br>{label(y)}: %{{y:,}}<extra></extra>"))
    if np.isfinite(slope):
        xs = np.array([d[x].min(), d[x].max()], dtype=float)
        fig.add_trace(go.Scatter(x=xs, y=slope * xs + icept, mode="lines", name="trend", hoverinfo="skip",
                                 line=dict(color=T.INK2, width=1.5, dash="dash")))
    fig.update_layout(T.layout(showlegend=bool(color), xaxis=dict(title=dict(text=ch["x_label"]), showgrid=True),
                               yaxis=dict(title=dict(text=ch["y_label"]))))
    t = d[[x, y] + ([color] if color else [])].rename(columns={x: "x", y: "y", color: "series"} if color else {x: "x", y: "y"})
    t.attrs.update(r=r, n=n, slope=float(slope))
    return fig, t, " ".join(notes)


def heatmap(ch, df):
    x, y, freq = ch["x"], ch["y"], ch.get("freq", "month")
    measure = ch.get("value") if ch["agg"] != "count" else None
    d, notes = prepare(df, ch, cats=[y] + ([] if kind(df[x]) == "date" else [x]), needed=[x, y, measure])
    is_date = kind(d[x]) == "date"
    d["_x"] = d[x].dt.to_period(FREQS[freq]).dt.to_timestamp() if is_date else d[x].astype("string").map(label)
    d["_y"] = d[y].astype("string").map(label)
    t = aggregate(d, ["_x", "_y"], ch["agg"], ch.get("value"), ch.get("of")).reset_index().rename(columns={"_x": "x", "_y": "y"})
    ys = t.groupby("y")["value"].sum().sort_values(ascending=False).index[:25]
    xs = (list(pd.period_range(t["x"].min(), t["x"].max(), freq=FREQS[freq]).to_timestamp()) if is_date
          else t.groupby("x")["value"].sum().sort_values(ascending=False).index[:25])
    if t["y"].nunique() > 25 or (not is_date and t["x"].nunique() > 25):
        notes.append("Showing the 25 largest rows and columns.")
    t = t[t["y"].isin(ys) & t["x"].isin(xs)]
    grid = t.pivot(index="y", columns="x", values="value").reindex(index=ys[::-1], columns=xs)
    xlab = [period_label(v, freq) for v in grid.columns] if is_date else [str(v) for v in grid.columns]
    unit = value_unit(ch)
    custom = [[f"{r} · {c}: {fmt(v, unit)}" for c, v in zip(xlab, row)] for r, row in zip(grid.index, grid.values)]
    fig = go.Figure(go.Heatmap(z=grid.values, x=xlab, y=[str(v) for v in grid.index], colorscale=T.scale(T.SEQ),
                               customdata=custom, hovertemplate="%{customdata}<extra></extra>", xgap=1, ygap=1,
                               colorbar=dict(title=dict(text=unit or ""), thickness=12),
                               texttemplate="%{z:" + d3(t["value"]) + "}" if grid.size <= (60 if ch.get("compact") else 300) else None))
    fig.update_layout(T.layout(height=max(320, 26 * len(grid) + 120), xaxis=dict(title=dict(text=ch["x_label"]), type="category"),
                               yaxis=dict(title=dict(text=label(y)), showgrid=False, type="category")))
    if is_date:
        t["x"] = [period_label(v, freq) for v in t["x"]]
    return fig, t, " ".join(notes)


def calendar(ch, df):
    x = ch["x"]
    measure = ch.get("value") if ch["agg"] != "count" else None
    d, notes = prepare(df, ch, needed=[x, measure])
    d["_year"], d["_month"] = d[x].dt.year, d[x].dt.month
    t = aggregate(d, ["_year", "_month"], ch["agg"], ch.get("value"), ch.get("of")).reset_index().rename(
        columns={"_year": "year", "_month": "month"})
    years = range(int(t["year"].min()), int(t["year"].max()) + 1)
    grid = t.pivot(index="year", columns="month", values="value").reindex(index=years, columns=range(1, 13))
    grid = grid.sort_index(ascending=False)
    empty = int(grid.isna().all(axis=1).sum())
    if empty:
        notes.append(f"{empty} years without data are left blank.")
    unit = value_unit(ch)
    custom = [[f"{MONTHS[m - 1]} {yr}: {fmt(v, unit)}" for m, v in zip(range(1, 13), row)] for yr, row in zip(grid.index, grid.values)]
    cell = ".3~s" if t["value"].abs().max() >= 10_000 else d3(t["value"])   # 17,484 -> 17.5k
    fig = go.Figure(go.Heatmap(z=grid.values, x=MONTHS, y=[str(v) for v in grid.index], colorscale=T.scale(T.SEQ),
                               customdata=custom, hovertemplate="%{customdata}<extra></extra>", xgap=2, ygap=2,
                               colorbar=dict(title=dict(text=unit or ""), thickness=12),
                               texttemplate="%{z:" + cell + "}" if grid.size <= (60 if ch.get("compact") else 240) else None))
    fig.update_layout(T.layout(height=max(300, 30 * len(grid) + 110), xaxis=dict(title=dict(text="Month"), type="category"),
                               yaxis=dict(title=dict(text="Year"), showgrid=False, type="category")))
    t["month_name"] = [MONTHS[m - 1] for m in t["month"]]
    return fig, t, " ".join(notes)


def _pack(widths, per_row):
    rows, row, used = [], [], 0
    for i, w in enumerate(widths):
        if row and used + w > per_row:
            rows.append(row)
            row, used = [], 0
        row.append(i)
        used += w
    return rows + [row] if row else rows


def grid(items, per_row):
    """Slots per chart and rows for a one-screen grid. A "wide" chart takes two slots, unless that
    pushes the grid past two rows when the charts would fit in two; then the last wide ones shrink."""
    widths = [min(2 if c.get("wide") else 1, per_row) for c in items]
    while len(_pack(widths, per_row)) > 2 and len(items) <= 2 * per_row and 2 in widths:
        widths[len(widths) - 1 - widths[::-1].index(2)] = 1
    return widths, _pack(widths, per_row)


BUILDERS = {"line": line, "bar": bar, "top_n": bar, "stacked_bar": stacked_bar, "histogram": histogram, "box": box,
            "scatter": scatter, "heatmap": heatmap, "calendar": calendar}


def build(ch, df, height=None):
    """height: None keeps each chart's own height; a number sets it (pixels); "auto" lets the
    chart fill its box on the page. With a height, charts are drawn compact for a one-screen grid."""
    fig, table, note = BUILDERS[ch["type"]](dict(ch, compact=bool(height)), df)
    fig.update_layout(modebar=dict(remove=["select2d", "lasso2d", "autoScale2d"]))
    if height:
        fig.update_layout(margin=dict(l=4, r=8, t=28, b=4), font=dict(size=12),
                          legend=dict(font=dict(size=11)))
        if height == "auto":
            fig.layout.height = None
            fig.update_layout(autosize=True)
        else:
            fig.update_layout(height=int(height))
    return fig, table, note
