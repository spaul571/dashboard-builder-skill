"""Profile a data file before charting it: size, columns, types, missing values,
sample rows and cleaning hints.

    python profile_data.py DATA [--sheet NAME] [--header N] [--rows 5] [--out work/profile.json]

The data file is only read, never changed. Values from the data are printed shortened, as data.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # also works under python -I
# common first: if pandas is missing, it prints the install command instead of a traceback
from common import cellmap, kind_of, parse_dates, read_table, run_logged, sha256, short, utf8_console, write_json
import pandas as pd  # noqa: E402

TOTALS = re.compile(r"(?i)\b(total|sub-?total|grand total|aggregate|national average|average|all)\b")
SENTINELS = (-999, -9999, -99, 9999, 99999)
UNIT_COLUMN = re.compile(r"(?i)^(unit|units|uom|currency|measure|unit of measure)$")


def column_info(s, kind):
    v = s.dropna()
    info = {"name": str(s.name), "kind": kind, "dtype": str(s.dtype), "missing": int(s.isna().sum()),
            "missing_pct": round(100 * float(s.isna().mean()), 1) if len(s) else 0.0, "unique": int(v.nunique())}
    if v.empty:
        return info
    if kind == "number":
        info.update(min=float(v.min()), max=float(v.max()), mean=round(float(v.mean()), 4), median=float(v.median()))
    elif kind in ("date", "date_as_text"):
        d = v if kind == "date" else parse_dates(v)
        info.update(min=str(d.min().date()), max=str(d.max().date()))
    if kind not in ("number", "date"):
        info["top"] = {short(k): int(n) for k, n in v.astype(str).value_counts().head(8).items()}
    info["examples"] = [short(x) for x in v.astype(str).drop_duplicates().head(3)]
    return info


def hints(df, infos):
    out = []
    unnamed = [c for c in df.columns if str(c).startswith("Unnamed")]
    if len(unnamed) >= max(2, len(df.columns) // 2):
        out.append("Many columns have no name, so the header may not be on the first row. "
                   "Run again with --header 1 (or 2, 3).")
    dup = int(df.duplicated().sum())
    if dup:
        out.append(f"{dup:,} duplicate rows: clean_data.py removes them.")
    numeric = [i["name"] for i in infos if i["kind"] in ("number", "number_as_text")
               and not re.search(r"(?i)^(lat|latitude|lon|lng|longitude|year|month|day)$", i["name"])]
    totals = [n for n in numeric if re.search(r"(?i)\btotal\b", n)]
    years = [c for c in map(str, df.columns) if re.fullmatch(r"(19|20)\d\d", c)]
    if len(years) >= 3:
        out.append(f"{len(years)} columns are years ({years[0]}…{years[-1]}): reshape them into long form "
                   "with plan step 'melt' to chart them over time.")
    elif len(numeric) >= 6:
        out.append(f"{len(numeric)} number columns: if they measure the same thing (for example one column per "
                   "crime type), reshape them into long form with plan step 'melt' to chart and filter them together. "
                   "Leave out columns that are totals of the others.")
    if totals:
        out.append(f"{', '.join(repr(t) for t in totals)} look like totals of other columns: never add them to those columns.")
    for col, i in zip(df.columns, infos):
        s, name, kind = df[col], i["name"], i["kind"]
        v = s.dropna()
        if kind == "number_as_text":
            out.append(f"'{name}' holds numbers stored as text (e.g. {', '.join(i['examples'])}): clean_data.py converts them.")
        if kind == "date_as_text":
            out.append(f"'{name}' holds dates stored as text: clean_data.py turns them into dates.")
        if i["missing_pct"] >= 20 and kind != "empty":
            out.append(f"'{name}' is {i['missing_pct']}% empty: decide to drop, fill or keep these rows (plan step 'missing').")
        if kind == "empty":
            out.append(f"'{name}' is empty: clean_data.py drops it.")
        elif i["unique"] == 1 and len(df) > 1:
            out.append(f"'{name}' has one value only ({i['examples'][0]}): it adds no information (plan step 'drop_columns').")
        if kind == "id":
            out.append(f"'{name}' looks like an ID: use it for labels or counts, not as a measure.")
        if kind in ("category", "text") and not v.empty:
            labels = v.astype(str)
            keys = labels.str.casefold().str.replace(r"\s+", " ", regex=True).str.strip()
            if keys.nunique() < labels.nunique():
                out.append(f"'{name}' has labels that differ only in capitals or spaces: clean_data.py merges them.")
            totals = labels[labels.str.contains(TOTALS, regex=True)]
            if len(totals):
                ex = ", ".join(short(x, 30) for x in totals.drop_duplicates().head(3))
                out.append(f"'{name}' has values that look like totals or averages ({ex}; {len(totals):,} rows) mixed with "
                           "detail rows. Sums would count them twice: drop them, or keep only them (plan steps 'drop_rows' / 'keep_rows').")
            if UNIT_COLUMN.match(name) and i["unique"] > 1:
                out.append(f"'{name}' has {i['unique']} different units ({', '.join(i['examples'])}): never add or "
                           "average values across units. Filter or chart one unit at a time.")
        if kind == "number" and not v.empty:
            for code in SENTINELS:
                n = int((v == code).sum())
                if n and n >= 0.01 * len(v):
                    out.append(f"'{name}' has the value {code} in {n:,} rows, which may be a code for 'missing' "
                               "(plan step 'na_values').")
        if kind in ("date", "date_as_text") and len(v) > 1:
            d = (v if kind == "date" else parse_dates(v)).dropna()
            months = d.dt.to_period("M")
            span = pd.period_range(months.min(), months.max(), freq="M")
            gaps = len(span) - months.nunique()
            if gaps and months.nunique() >= 3:
                out.append(f"'{name}' runs from {span[0]} to {span[-1]}, but {gaps} of {len(span)} months have no rows: "
                           "time charts will show gaps there.")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("data", help="CSV, TSV, Excel or Parquet file")
    ap.add_argument("--sheet", help="Excel sheet name (default: the first sheet)")
    ap.add_argument("--header", type=int, default=0, help="row number of the header, counting from 0")
    ap.add_argument("--rows", type=int, default=5, help="number of sample rows")
    ap.add_argument("--out", default="work/profile.json", help="where to save the full profile (JSON)")
    a = ap.parse_args()
    utf8_console()

    df, info = read_table(a.data, a.sheet, a.header)
    infos = [column_info(df[c], kind_of(df[c])) for c in df.columns]
    profile = {**info, "sha256": sha256(a.data), "rows": len(df), "columns": len(df.columns),
               "duplicate_rows": int(df.duplicated().sum()), "column_info": infos,
               "sample_rows": cellmap(df.head(a.rows).astype(str), short).to_dict("records"),
               "hints": hints(df, infos)}
    write_json(a.out, profile)

    where = f", sheet '{info['sheet']}' of {info['sheets']}" if "sheet" in info else ""
    print(f"File: {Path(a.data).name} ({info['format']}{where})")
    print(f"Rows: {len(df):,}   Columns: {len(df.columns)}   Duplicate rows: {profile['duplicate_rows']:,}")
    print("\nColumns:")
    width = min(32, max(len(i["name"]) for i in infos) + 2) if infos else 10
    def num(x):
        return x if isinstance(x, str) else f"{x:,.0f}" if float(x).is_integer() else f"{x:,.2f}" if abs(x) >= 1 else f"{x:.3g}"

    for i in infos:
        if "min" in i:
            values = f"{num(i['min'])} … {num(i['max'])}"
        else:
            values = ", ".join(i.get("examples", []))
        print(f"  {short(i['name'], width - 2):<{width}}{i['kind']:<16}{i['missing_pct']:>6}% empty"
              f"{i['unique']:>9,} unique   {values}")
    print(f"\nFirst {min(a.rows, len(df))} rows:")
    print(cellmap(df.head(a.rows).astype(str), lambda x: short(x, 18)).to_string(index=False))
    print("\nHints:" if profile["hints"] else "\nHints: none")
    for h in profile["hints"]:
        print(f"  - {h}")
    print(f"\nFull profile saved to {a.out}")


if __name__ == "__main__":
    run_logged(main)
