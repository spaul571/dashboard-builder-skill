# Cleaning plan

`clean_data.py` always runs the safe fixes. Write a plan only for what the profile hints or the request call for.

A plan is a JSON list of steps, applied in order after the safe fixes:

```json
[
  {"op": "drop_rows", "column": "market", "contains": "National Average"},
  {"op": "keep_rows", "column": "pricetype", "in": ["Retail"]},
  {"op": "missing", "column": "price", "strategy": "drop"}
]
```

Run: `python SKILL/scripts/clean_data.py DATA --plan work/clean_plan.json --out work/clean.parquet`

## Safe fixes (always on)

Tidy column names; trim spaces and stray quotes in text; drop repeated header rows and `#tag` rows;
drop empty rows and columns; numbers stored as text (`1,234`, `৳ 500`, `12%`, `(300)`, Bangla digits)
become numbers; dates stored as text become dates (day first unless the data shows otherwise);
labels that differ only in capitals or spaces are merged; exact duplicate rows are removed.
Missing values are counted but never filled without a plan; outliers are counted but never removed.

## Steps

| op | Keys | Does |
|---|---|---|
| `drop_rows` | `column` + a condition | Removes matching rows (totals, averages, test rows) |
| `keep_rows` | `column` + a condition | Keeps only matching rows (one unit, one price type) |
| `na_values` | `values`, `columns` (list, or `"*"`) | Treats codes such as `-999` or `"-"` as missing |
| `missing` | `column`, `strategy` | `drop`, `value` (+ `value`), `zero`, `mean`, `median`, `mode`, `ffill`, `bfill` (+ optional `by`, `order`), `flag` (adds `<column>_missing`) |
| `rename` | `columns`: {"old": "new"} | Renames columns |
| `map_values` | `column`, `map`: {"old": "new"} | Merges or renames labels, e.g. two spellings of one rice variety |
| `keep_columns` / `drop_columns` | `columns` | Keeps or drops columns |
| `to_number` | `column` | Forces numbers; text that is not a number becomes missing |
| `to_date` | `column`, optional `format`, `dayfirst` | Forces dates |
| `melt` | `id_columns`, optional `value_columns`, `name`, `value` | Wide to long: one column per type or year becomes two columns |
| `derive` | `column` + `from` and `part` | Date part: `year`, `quarter`, `month`, `month_name`, `weekday`, `hour`, `month_start` |
| `derive` | `column` + `ratio`: [a, b], optional `scale` | a / b × scale (empty when b is 0) |
| `derive` | `column` + `sum`: [..] or `difference`: [a, b] | Row sum or a − b |
| `outliers` | `column`, optional `method` (`iqr`, `zscore`), `action` (`flag`, `clip`, `drop`) | Default: flag only, in `<column>_outlier` |

A condition is one or more of: `"in": [..]`, `"not_in": [..]`, `"contains": "text"`, `"min": x`, `"max": x`,
`"missing": true`. Several keys must all hold.

## Examples

Wide table, one column per crime type, with total columns that must not be added in:

```json
[
  {"op": "drop_columns", "columns": ["Recovery Total", "Total Cases"]},
  {"op": "melt", "id_columns": ["Month", "Police Unit"], "name": "Crime type", "value": "Cases"}
]
```

Price list that mixes market rows with averages, and retail with wholesale:

```json
[
  {"op": "keep_rows", "column": "pricetype", "in": ["Retail"]},
  {"op": "drop_rows", "column": "priceflag", "contains": "aggregate"},
  {"op": "rename", "columns": {"admin1": "division", "price": "price_bdt"}}
]
```

Sensor data with `-999` for missing readings, filled from the previous hour of the same station:

```json
[
  {"op": "na_values", "columns": ["pm25"], "values": [-999]},
  {"op": "missing", "column": "pm25", "strategy": "ffill", "by": ["station"], "order": "time"}
]
```

## Rules

- Never fill missing values just to make a chart look complete; leaving gaps is honest.
- Drop rows that are totals or averages of other rows, or keep only them, but never mix both.
- Never add or average values across different units or price types; filter to one first.
- Every step is logged in `cleaning_log.json`; report the important ones to the user.
