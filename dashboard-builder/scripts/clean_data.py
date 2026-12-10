"""Clean and prepare a data file for charts. The input file is never changed.

    python clean_data.py DATA [--sheet NAME] [--header N] [--plan work/clean_plan.json] [--out work/clean.parquet]

Safe fixes always run, and each one is logged: tidy column names, trim text, drop repeated
header rows and empty rows or columns, turn numbers and dates stored as text into real
numbers and dates, merge labels that differ only in capitals or spaces, drop duplicate rows.
A plan (a JSON list of steps, see references/cleaning.md) adds more: drop or keep rows,
codes for missing values, fill missing values, rename, map values, keep or drop columns,
melt (wide to long), derive new columns, outliers.

Writes the cleaned table (Parquet, or CSV if --out ends in .csv) and cleaning_log.json next to it.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # also works under python -I
# common first: if pandas is missing, it prints the install command instead of a traceback
from common import (fail, is_text, kind_of, not_found, parse_dates, parse_numbers, read_json, read_table,
                    run_logged, sha256, short, utf8_console, write_json)
import pandas as pd  # noqa: E402

OPS = {"drop_rows": ["column"], "keep_rows": ["column"], "na_values": ["values"], "missing": ["column", "strategy"],
       "rename": ["columns"], "map_values": ["column", "map"], "keep_columns": ["columns"], "drop_columns": ["columns"],
       "to_number": ["column"], "to_date": ["column"], "melt": ["id_columns"], "derive": ["column"],
       "outliers": ["column"]}
PARTS = ("year", "quarter", "month", "month_name", "weekday", "hour", "month_start")


class Log:
    def __init__(self):
        self.steps = []

    def add(self, step, detail, before, after, changed=0):
        self.steps.append({"step": step, "detail": detail, "rows_before": int(before), "rows_after": int(after),
                           "cells_changed": int(changed)})


def changed_cells(old, new):
    a, b = old.astype("string").fillna("\0"), new.astype("string").fillna("\0")
    return int((a != b).sum())


# ---------------------------------------------------------------------------
# safe automatic fixes
# ---------------------------------------------------------------------------
def tidy_names(df, log):
    names, seen = [], set()
    for i, c in enumerate(df.columns):
        n = re.sub(r"\s+", " ", str(c)).strip() or f"column_{i + 1}"
        base, k = n, 2
        while n in seen:
            n, k = f"{base}_{k}", k + 1
        seen.add(n)
        names.append(n)
    renamed = sum(str(a) != b for a, b in zip(df.columns, names))
    df = df.set_axis(names, axis=1)
    if renamed:
        log.add("tidy column names", f"{renamed} column names trimmed, filled in or made unique", len(df), len(df))
    return df


def trim_text(df, log):
    total, cols = 0, []
    for c in df.columns:
        if not is_text(df[c]):
            continue
        old = df[c]
        t = old.astype("string").str.replace(r"\s+", " ", regex=True).str.strip()
        odd = (t.str.count('"').fillna(0).astype(int) % 2 == 1)        # a stray quote, e.g. 'belt 10-12)"'
        t = t.where(~odd, t.str.strip('"').str.strip())
        t = t.mask(t == "")
        n = changed_cells(old, t)
        df[c] = t
        if n:
            total += n
            cols.append(c)
    if total:
        log.add("trim text", f"{total:,} text cells trimmed (extra spaces, stray quotes, blanks) in {', '.join(cols)}",
                len(df), len(df), total)
    return df


def drop_header_rows(df, log):
    names = {c: str(c).strip().casefold() for c in df.columns}
    text = df.astype("string").apply(lambda s: s.str.strip().str.casefold())
    filled = text.notna().sum(axis=1).clip(lower=1)
    same = sum((text[c] == n).fillna(False).astype(int) for c, n in names.items())
    repeat = same / filled >= 0.8
    tags = text.head(3).apply(lambda s: s.str.startswith("#")).fillna(False).sum(axis=1) / filled.head(3) >= 0.5
    drop = repeat | tags.reindex(df.index, fill_value=False)
    if drop.any():
        n = len(df)
        df = df[~drop]
        log.add("drop header rows", f"{int(drop.sum())} rows that repeat the header or hold #tags", n, len(df))
    return df


def drop_empty(df, log):
    empty = [c for c in df.columns if df[c].isna().all()]
    if empty:
        df = df.drop(columns=empty)
        log.add("drop empty columns", ", ".join(empty), len(df), len(df))
    n = len(df)
    df = df.dropna(how="all")
    if len(df) < n:
        log.add("drop empty rows", f"{n - len(df):,} rows with no values", n, len(df))
    return df


def day_first(s):
    """Day/month order of dates like 03/04/2024: day first unless the data shows otherwise."""
    parts = s.astype("string").str.extract(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-]\d{2,4}").dropna().astype(int)
    if parts.empty:
        return True, ""
    if (parts[0] > 12).any():
        return True, ""
    if (parts[1] > 12).any():
        return False, ""
    return True, " (day/month order assumed: day first)"


def fix_types(df, log):
    for c in list(df.columns):
        s = df[c]
        if not is_text(s) or s.dropna().empty:
            continue
        kind = kind_of(s)
        if kind == "number_as_text":
            new = parse_numbers(s)
            what = "numbers stored as text"
            note = ""
        elif kind == "date_as_text":
            dayfirst, note = day_first(s.dropna())
            new = parse_dates(s, dayfirst=dayfirst)
            what = "dates stored as text"
        else:
            continue
        lost = s.notna() & new.isna()
        ex = ", ".join(repr(short(x, 20)) for x in s[lost].drop_duplicates().head(3))
        detail = f"'{c}' converted" + note + (f"; {int(lost.sum())} values could not be read and are now empty ({ex})" if lost.any() else "")
        df[c] = new
        log.add(what, detail, len(df), len(df), s.notna().sum())
    return df


def merge_labels(df, log):
    for c in df.columns:
        s = df[c]
        if not is_text(s):
            continue
        v = s.dropna().astype("string")
        if v.empty or v.nunique() > 5000:        # shortcut: very long text columns are skipped
            continue
        key = v.str.casefold()
        if key.nunique() == v.nunique():
            continue
        best = {}
        for label in v.value_counts().index:      # most frequent spelling first
            best.setdefault(label.casefold(), label)
        new = s.astype("string").str.casefold().map(best).astype("string")
        n = changed_cells(s, new)
        merged = sorted({x for x in v.unique() if best[x.casefold()] != x})
        df[c] = new
        log.add("merge label spellings", f"'{c}': {len(merged)} spellings merged (e.g. "
                + ", ".join(f"'{short(x, 20)}' → '{short(best[x.casefold()], 20)}'" for x in merged[:3]) + ")",
                len(df), len(df), n)
    return df


def drop_duplicates(df, log):
    n = len(df)
    df = df.drop_duplicates()
    if len(df) < n:
        log.add("drop duplicate rows", f"{n - len(df):,} exact duplicates removed", n, len(df))
    return df


# ---------------------------------------------------------------------------
# plan steps
# ---------------------------------------------------------------------------
def need(df, col):
    if col not in df.columns:
        fail(f"column {col!r} not found. Columns now: {', '.join(map(repr, df.columns[:60]))}")
    return col


def values_in(s, values):
    values = values if isinstance(values, list) else [values]
    if pd.api.types.is_numeric_dtype(s):
        return s.isin(pd.to_numeric(pd.Series(values, dtype=object), errors="coerce").dropna())
    if pd.api.types.is_datetime64_any_dtype(s):
        return s.isin(pd.to_datetime(pd.Series(values, dtype=object), errors="coerce").dropna())
    return s.astype("string").isin([str(v) for v in values]).fillna(False).astype(bool)


def bound(s, value):
    return pd.Timestamp(value) if pd.api.types.is_datetime64_any_dtype(s) else float(value)


def row_mask(df, step):
    s = df[need(df, step["column"])]
    m = pd.Series(True, index=df.index)
    if "in" in step:
        m &= values_in(s, step["in"])
    if "not_in" in step:
        m &= ~values_in(s, step["not_in"])
    if "contains" in step:
        m &= s.astype("string").str.contains(str(step["contains"]), case=False, regex=False).fillna(False).astype(bool)
    if "min" in step:
        m &= (s >= bound(s, step["min"])).fillna(False).astype(bool)
    if "max" in step:
        m &= (s <= bound(s, step["max"])).fillna(False).astype(bool)
    if step.get("missing") is True:
        m &= s.isna()
    if not any(k in step for k in ("in", "not_in", "contains", "min", "max", "missing")):
        fail(f"step {step['op']!r} needs a condition: in, not_in, contains, min, max or missing")
    return m


def fill_missing(df, step):
    c, how = need(df, step["column"]), step["strategy"]
    s = df[c]
    by = step.get("by") or []
    by = [need(df, b) for b in ([by] if isinstance(by, str) else by)]
    if how == "drop":
        return df[s.notna()]
    if how == "flag":
        df[f"{c}_missing"] = s.isna()
        return df
    if how in ("value", "zero"):
        df[c] = s.fillna(0 if how == "zero" else step.get("value"))
        return df
    if how in ("mean", "median"):
        if not pd.api.types.is_numeric_dtype(s):
            fail(f"'{c}' is not a number column, so it cannot be filled with the {how}")
        fill = df.groupby(by)[c].transform(how) if by else s.agg(how)
        df[c] = s.fillna(fill)
        return df
    if how == "mode":
        mode = s.mode()
        df[c] = s.fillna(mode.iloc[0]) if len(mode) else s
        return df
    if how in ("ffill", "bfill"):
        if step.get("order"):
            df = df.sort_values(by + [need(df, step["order"])], kind="stable")
        g = df.groupby(by)[c] if by else df[c]
        df[c] = g.ffill() if how == "ffill" else g.bfill()
        return df
    fail(f"unknown strategy {how!r}: use drop, value, zero, mean, median, mode, ffill, bfill or flag")


def derive(df, step):
    new = step["column"]
    if "part" in step:
        s = df[need(df, step["from"])]
        if not pd.api.types.is_datetime64_any_dtype(s):
            fail(f"'{step['from']}' is not a date column; convert it first with step 'to_date'")
        part = step["part"]
        if part not in PARTS:
            fail(f"unknown part {part!r}: use one of {', '.join(PARTS)}")
        df[new] = {"year": lambda: s.dt.year, "quarter": lambda: s.dt.quarter, "month": lambda: s.dt.month,
                   "month_name": lambda: s.dt.strftime("%b"), "weekday": lambda: s.dt.strftime("%a"),
                   "hour": lambda: s.dt.hour, "month_start": lambda: s.dt.to_period("M").dt.to_timestamp()}[part]()
    elif "ratio" in step:
        a, b = (df[need(df, x)] for x in step["ratio"])
        df[new] = a / b.where(b != 0) * float(step.get("scale", 1))
    elif "sum" in step:
        df[new] = df[[need(df, x) for x in step["sum"]]].sum(axis=1, min_count=1)
    elif "difference" in step:
        a, b = (df[need(df, x)] for x in step["difference"])
        df[new] = a - b
    else:
        fail("step 'derive' needs one of: part (with from), ratio, sum or difference")
    return df


def outliers(df, step):
    c = need(df, step["column"])
    s = df[c]
    if not pd.api.types.is_numeric_dtype(s):
        fail(f"'{c}' is not a number column")
    if step.get("method", "iqr") == "zscore":
        lim = float(step.get("threshold", 3))
        lo, hi = s.mean() - lim * s.std(), s.mean() + lim * s.std()
    else:
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        k = float(step.get("factor", 1.5))
        lo, hi = q1 - k * (q3 - q1), q3 + k * (q3 - q1)
    out = (s < lo) | (s > hi)
    action = step.get("action", "flag")
    if action == "flag":
        df[f"{c}_outlier"] = out
    elif action == "clip":
        df[c] = s.clip(lo, hi)
    elif action == "drop":
        df = df[~out]
    else:
        fail(f"unknown action {action!r}: use flag, clip or drop")
    return df, int(out.sum())


def apply_step(df, step):
    op = step.get("op")
    if op not in OPS:
        fail(f"unknown plan step {op!r}. Steps: {', '.join(OPS)}")
    missing = [k for k in OPS[op] if k not in step]
    if missing:
        fail(f"plan step {op!r} needs: {', '.join(missing)}")
    note = ""
    if op in ("drop_rows", "keep_rows"):
        m = row_mask(df, step)
        df = df[~m] if op == "drop_rows" else df[m]
    elif op == "na_values":
        cols = df.columns if step.get("columns", "*") == "*" else [need(df, c) for c in step["columns"]]
        n = 0
        for c in cols:
            m = values_in(df[c], step["values"])
            n += int(m.sum())
            df[c] = df[c].mask(m)
        note = f"{n:,} cells set to empty"
    elif op == "missing":
        before = int(df[need(df, step["column"])].isna().sum())
        df = fill_missing(df, step)
        note = f"{before:,} empty cells in '{step['column']}' handled with '{step['strategy']}'"
    elif op == "rename":
        for old in step["columns"]:
            need(df, old)
        df = df.rename(columns=step["columns"])
    elif op == "map_values":
        c = need(df, step["column"])
        old = df[c]
        df[c] = old.replace({k: v for k, v in step["map"].items()})
        note = f"{changed_cells(old, df[c]):,} cells changed"
    elif op == "keep_columns":
        df = df[[need(df, c) for c in step["columns"]]]
    elif op == "drop_columns":
        df = df.drop(columns=[need(df, c) for c in step["columns"]])
    elif op == "to_number":
        c = need(df, step["column"])
        df[c] = parse_numbers(df[c]) if is_text(df[c]) else pd.to_numeric(df[c], errors="coerce")
    elif op == "to_date":
        c = need(df, step["column"])
        fmt = step.get("format")
        df[c] = pd.to_datetime(df[c], format=fmt, errors="coerce") if fmt else parse_dates(df[c], step.get("dayfirst", True))
    elif op == "melt":
        ids = [need(df, c) for c in step["id_columns"]]
        if step.get("value_columns"):
            vals, left = [need(df, c) for c in step["value_columns"]], []
        else:   # totals of other columns, and date parts such as Year, would be counted as if they were categories
            numeric = [c for c in df.columns if c not in ids and pd.api.types.is_numeric_dtype(df[c])]
            left = [c for c in numeric if re.search(r"(?i)\btotal\b|^(year|month|day|quarter|week)$", str(c))]
            vals = [c for c in numeric if c not in left]
        df = df.melt(id_vars=ids, value_vars=vals, var_name=step.get("name", "variable"),
                     value_name=step.get("value", "value"))
        note = f"{len(vals)} columns into '{step.get('name', 'variable')}' and '{step.get('value', 'value')}'"
        if left:
            note += f"; left out {', '.join(map(repr, left))} (totals or date parts; list them in value_columns to keep them)"
    elif op == "derive":
        df = derive(df, step)
        note = f"new column '{step['column']}'"
    elif op == "outliers":
        df, n = outliers(df, step)
        note = f"{n:,} outliers in '{step['column']}' ({step.get('action', 'flag')})"
    return df, note


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("data", help="CSV, TSV, Excel or Parquet file (only read)")
    ap.add_argument("--sheet", help="Excel sheet name (default: the first sheet)")
    ap.add_argument("--header", type=int, default=0, help="row number of the header, counting from 0")
    ap.add_argument("--plan", help="JSON file with extra cleaning steps (see references/cleaning.md)")
    ap.add_argument("--out", default="work/clean.parquet", help="cleaned table: .parquet (default) or .csv")
    a = ap.parse_args()
    utf8_console()

    src, out = Path(a.data).resolve(), Path(a.out).resolve()
    if out == src:
        fail("--out must not be the input file: the input is never overwritten")
    if not src.is_file():
        fail(not_found(a.data))
    digest = sha256(src)
    df, info = read_table(src, a.sheet, a.header)
    rows_in, cols_in = df.shape
    log = Log()
    for fix in (tidy_names, trim_text, drop_header_rows, drop_empty, fix_types, merge_labels, drop_duplicates):
        df = fix(df, log)

    plan = read_json(a.plan, "plan") if a.plan else []
    plan = plan.get("steps", []) if isinstance(plan, dict) else plan
    for step in plan:
        if not isinstance(step, dict):
            fail(f"each plan step must be an object like {{\"op\": \"drop_rows\", ...}}, got {short(step)}")
        n = len(df)
        df, note = apply_step(df, step)
        detail = ", ".join(f"{k}={short(v, 60)}" for k, v in step.items() if k != "op")
        log.add(f"plan: {step['op']}", detail + (f" ({note})" if note else ""), n, len(df))

    df = df.reset_index(drop=True)
    for c in df.columns:                         # Parquet needs one type per column
        if pd.api.types.is_object_dtype(df[c]):
            num = pd.to_numeric(df[c], errors="coerce")
            df[c] = num if num.notna().sum() == df[c].notna().sum() else df[c].astype("string")
    if df.empty:
        fail("no rows left after cleaning; check the plan's drop_rows / keep_rows steps")

    kinds = {c: kind_of(df[c]) for c in df.columns}
    missing = {c: int(n) for c, n in df.isna().sum().items() if n}
    flagged = {}
    for c, k in kinds.items():
        if k == "number" and df[c].nunique() > 10:
            q1, q3 = df[c].quantile(0.25), df[c].quantile(0.75)
            n = int(((df[c] < q1 - 1.5 * (q3 - q1)) | (df[c] > q3 + 1.5 * (q3 - q1))).sum())
            if n:
                flagged[c] = n

    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False, encoding="utf-8") if out.suffix.lower() == ".csv" else df.to_parquet(out, index=False)
    if sha256(src) != digest:
        fail("the input file changed while cleaning; this should never happen")
    write_json(out.parent / "cleaning_log.json", {
        "input": str(src), "input_sha256": digest, **{k: v for k, v in info.items() if k in ("sheet", "encoding", "separator")},
        "output": str(out), "rows_in": rows_in, "columns_in": cols_in, "rows_out": len(df), "columns_out": len(df.columns),
        "steps": log.steps, "missing_after": missing, "possible_outliers_kept": flagged, "column_kinds": kinds})

    print(f"Cleaned {Path(a.data).name}: {rows_in:,} rows × {cols_in} columns → {len(df):,} rows × {len(df.columns)} columns")
    print("Steps:" if log.steps else "Steps: none needed")
    for s in log.steps:
        print(f"  - {s['step']}: {s['detail']}" + (f" [{s['rows_before']:,} → {s['rows_after']:,} rows]"
                                                  if s["rows_before"] != s["rows_after"] else ""))
    print("Empty cells left: " + (", ".join(f"{c} {n:,}" for c, n in missing.items()) if missing else "none"))
    if flagged:
        print("Possible outliers (IQR rule, kept): " + ", ".join(f"{c} {n:,}" for c, n in flagged.items()))
    print("Columns now: " + ", ".join(f"{c} ({k})" for c, k in kinds.items()))
    print(f"Wrote {a.out} and {Path(a.out).parent / 'cleaning_log.json'}. The input file is unchanged.")


if __name__ == "__main__":
    run_logged(main)
