"""The numbers behind each chart and KPI, as ready-to-print text.

The dashboard turns them into one-line captions; the story page uses them as
placeholders ({chart_id.key}), so every number in the text is computed, never typed.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import charts as C

fmt = C.fmt


def pct(new, old):
    if old is None or new is None or not np.isfinite(old) or not np.isfinite(new) or old == 0:
        return None
    return 100 * (new - old) / abs(old)


def signed_pct(v):
    return C.fmt(v, "%", signed=True) if v is not None else "n/a"


def _period(row, freq):
    return row.get("period") or C.period_label(row["x"], freq)


def _line(ch, t, f):
    unit, freq = C.value_unit(ch), ch.get("freq", "month")
    if "series" in t:
        if ch["agg"] in ("sum", "count"):
            t = t.groupby("x", as_index=False)["value"].sum()
        else:
            top = t.groupby("series")["value"].count().idxmax()
            f["series"] = str(top)
            t = t[t["series"] == top]
    t = t.dropna(subset=["value"]).sort_values("x").reset_index(drop=True)
    if t.empty:
        return
    is_date = pd.api.types.is_datetime64_any_dtype(t["x"])
    name = (lambda i: C.period_label(t["x"][i], freq)) if is_date else (lambda i: str(t["x"][i]))
    first, last = t["value"].iloc[0], t["value"].iloc[-1]
    hi, lo = int(t["value"].idxmax()), int(t["value"].idxmin())
    f.update(first=fmt(first, unit), first_period=name(0), last=fmt(last, unit), last_period=name(len(t) - 1),
             change_pct=signed_pct(pct(last, first)), peak=fmt(t["value"][hi], unit), peak_period=name(hi),
             low=fmt(t["value"][lo], unit), low_period=name(lo), mean=fmt(t["value"].mean(), unit), periods=str(len(t)))
    if is_date:
        year_ago = t.loc[t["x"] == t["x"].iloc[-1] - pd.DateOffset(years=1), "value"]
        if len(year_ago):
            f["yoy_pct"] = signed_pct(pct(last, year_ago.iloc[0]))
            f["year_ago"] = fmt(year_ago.iloc[0], unit)


def _bar(ch, t, f):
    unit = C.value_unit(ch)
    t = t.dropna(subset=["value"]).sort_values("value", ascending=False).reset_index(drop=True)
    if t.empty:
        return
    low_name, low_value = t.attrs.get("lowest") or (t["x"].iloc[-1], t["value"].iloc[-1])
    f.update(top=str(t["x"][0]), top_value=fmt(t["value"][0], unit), bottom=str(low_name),
             bottom_value=fmt(low_value, unit), groups=str(len(t)))
    if len(t) > 1:
        f.update(second=str(t["x"][1]), second_value=fmt(t["value"][1], unit))
        if low_value > 0:
            f["top_vs_bottom"] = f"{t['value'][0] / low_value:,.1f}"
    total = t.attrs.get("total")
    if ch["agg"] in ("sum", "count") and total:
        f.update(total=fmt(total, unit), top_share=fmt(100 * t["value"][0] / total, "%"),
                 top3_share=fmt(100 * t["value"].head(3).sum() / total, "%"))


def _stacked(ch, t, f):
    by = t.groupby("series")["raw"].sum().sort_values(ascending=False)
    if by.empty:
        return
    f.update(largest_part=str(by.index[0]), parts=str(len(by)))
    if ch.get("normalize") or ch["agg"] in ("sum", "count"):
        f["largest_share"] = fmt(100 * by.iloc[0] / by.sum(), "%")
    last = t[t["x"] == t["x"].max()] if "period" in t else None
    if last is not None and len(last):
        row = last.sort_values("raw", ascending=False).iloc[0]
        share = 100 * row["raw"] / last["raw"].sum() if last["raw"].sum() else np.nan
        f.update(latest_period=str(row["period"]), latest_largest_part=str(row["series"]),
                 latest_largest_share=fmt(share, "%"))


def _hist(ch, t, f):
    a, unit = t.attrs, ch.get("unit")
    f.update(n=f"{a['n']:,}", mean=fmt(a["mean"], unit), median=fmt(a["median"], unit), q1=fmt(a["q1"], unit),
             q3=fmt(a["q3"], unit), outliers=f"{a['outliers']:,}")


def _box(ch, t, f):
    if t.empty:
        return
    unit = ch.get("unit")
    t = t.sort_values("median", ascending=False).reset_index(drop=True)
    f.update(highest_group=str(t["x"][0]), highest_median=fmt(t["median"][0], unit),
             lowest_group=str(t["x"].iloc[-1]), lowest_median=fmt(t["median"].iloc[-1], unit), groups=str(len(t)))


def _scatter(ch, t, f):
    r = t.attrs.get("r", np.nan)
    if not np.isfinite(r):
        return
    size = abs(r)
    f.update(r=f"{r:.2f}".replace("-", C.MINUS), n=f"{t.attrs['n']:,}",
             strength="strong" if size >= 0.7 else "moderate" if size >= 0.4 else "weak" if size >= 0.2 else "no clear",
             direction="positive" if r > 0 else "negative")


def _heatmap(ch, t, f):
    t = t.dropna(subset=["value"])
    if t.empty:
        return
    unit = C.value_unit(ch)
    hi, lo = t.loc[t["value"].idxmax()], t.loc[t["value"].idxmin()]
    f.update(max_x=str(hi["x"]), max_y=str(hi["y"]), max_value=fmt(hi["value"], unit),
             min_x=str(lo["x"]), min_y=str(lo["y"]), min_value=fmt(lo["value"], unit))


def _calendar(ch, t, f):
    t = t.dropna(subset=["value"])
    if t.empty:
        return
    unit = C.value_unit(ch)
    by_month = t.groupby("month_name", sort=False)["value"].mean()
    hi = t.loc[t["value"].idxmax()]
    f.update(peak_month=str(by_month.idxmax()), peak_month_value=fmt(by_month.max(), unit),
             low_month=str(by_month.idxmin()), low_month_value=fmt(by_month.min(), unit),
             peak_cell=f"{hi['month_name']} {int(hi['year'])}", peak_cell_value=fmt(hi["value"], unit))


FACTS = {"line": _line, "bar": _bar, "top_n": _bar, "stacked_bar": _stacked, "histogram": _hist, "box": _box,
         "scatter": _scatter, "heatmap": _heatmap, "calendar": _calendar}


def chart_facts(ch, table):
    """Formatted facts for one chart, e.g. {'peak': '1,234 cases', 'peak_period': 'Mar 2024'}."""
    f = {}
    FACTS[ch["type"]](ch, table, f)
    return f


def caption(ch, f):
    """One plain sentence or two from the facts; empty if there is nothing to say."""
    t = ch["type"]
    if t == "line" and "last" in f:
        who = f"{f['series']}: " if "series" in f else ""
        change = (f"{f['yoy_pct']} on a year earlier" if "yoy_pct" in f
                  else f"{f['change_pct']} since {f['first_period']}")
        return f"{who}Latest {f['last']} ({f['last_period']}), {change}. Peak {f['peak']} in {f['peak_period']}."
    if t in ("bar", "top_n") and "top" in f:
        share = f", {f['top_share']} of the total" if "top_share" in f else ""
        low = f" Lowest: {f['bottom']} ({f['bottom_value']})." if f.get("groups", "1") != "1" else ""
        return f"Highest: {f['top']} ({f['top_value']}{share}).{low}"
    if t == "stacked_bar" and "largest_part" in f:
        share = f" ({f['largest_share']})" if "largest_share" in f else ""
        latest = (f" In {f['latest_period']}: {f['latest_largest_part']}, {f['latest_largest_share']}."
                  if "latest_period" in f else "")
        return f"Largest part overall: {f['largest_part']}{share}.{latest}"
    if t == "histogram" and "median" in f:
        return (f"Median {f['median']}; the middle half lies between {f['q1']} and {f['q3']}. "
                f"{f['outliers']} unusually high or low values.")
    if t == "box" and "highest_group" in f:
        return (f"Highest median: {f['highest_group']} ({f['highest_median']}). "
                f"Lowest: {f['lowest_group']} ({f['lowest_median']}).")
    if t == "scatter" and "r" in f:
        return f"{f['strength'].capitalize()} {f['direction']} relationship (r = {f['r']}, {f['n']} rows)."
    if t == "heatmap" and "max_value" in f:
        return (f"Highest: {f['max_y']}, {f['max_x']} ({f['max_value']}). "
                f"Lowest: {f['min_y']}, {f['min_x']} ({f['min_value']}).")
    if t == "calendar" and "peak_month" in f:
        return (f"On average {f['peak_month']} is highest ({f['peak_month_value']}) and {f['low_month']} lowest "
                f"({f['low_month_value']}). Highest single month: {f['peak_cell']} ({f['peak_cell_value']}).")
    return ""


# ---------------------------------------------------------------------------
# KPI cards
# ---------------------------------------------------------------------------
def kpi_value(df, k):
    d = df[C.mask(df, k.get("where"))]
    agg, col = k["agg"], k.get("column")
    if d.empty:
        return float("nan")
    if agg == "count":
        return float(len(d))
    if agg == "nunique":
        return float(d[col].nunique())
    if agg == "share":
        w = pd.to_numeric(d[col], errors="coerce") if col else pd.Series(1.0, index=d.index)
        den = w.sum()
        return float(100 * w[C.mask(d, k.get("of"))].sum() / den) if den else float("nan")
    return float(d[col].agg(agg))


def kpi_text(df, k):
    return C.fmt(kpi_value(df, k), "%" if k["agg"] == "share" else k.get("unit"))


def kpi_trend(df, k, date_col, freq="month", last=24):
    """The KPI per period (for a sparkline), or None without a date column."""
    if not date_col or date_col not in df or df.empty:
        return None
    d = df[C.mask(df, k.get("where"))].dropna(subset=[date_col])
    if d.empty:
        return None
    d = d.assign(_p=d[date_col].dt.to_period(C.FREQS[freq]).dt.to_timestamp())
    s = C.aggregate(d, ["_p"], k["agg"], k.get("column"), k.get("of")).sort_index().tail(last)
    s = s.dropna()
    return [round(float(v), 4) for v in s] if len(s) > 1 else None


def kpi_facts(df, kpis):
    return {k["id"]: kpi_text(df, k) for k in kpis}
