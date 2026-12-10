# Run report: Bangladesh Police crime statistics

20 November 2026, 22:52 · Harness: Claude Code (VS Code extension) · Model: Claude Opus 5.5 (claude-opus-5-5)

Python 3.13.12 (streamlit 1.59.1, pandas 3.0.1, plotly 6.9.0, pyarrow 25.0.0, openpyxl 3.1.5). 14 commands in 5.7 minutes.

## Request

> use /dashboard-builder for this excel file

## Data

Bangladesh_Crime_Statistics_Jan2019-Sep2026.xlsx: 1,581 rows × 22 columns.
- 17 number columns: if they measure the same thing (for example one column per crime type), reshape them into long form with plan step 'melt' to chart and filter them together. Leave out columns that are totals of the others.
- 'Recovery Total', 'Total Cases' look like totals of other columns: never add them to those columns.

## Cleaning

1,581 rows before, 23,715 after. The input file was not changed.
- plan: drop_columns: columns=['Recovery Total', 'Total Cases']
- plan: melt: id_columns=['Month Tag', 'Year', 'Month', 'Police Unit', 'Unit Type'], name=Case type, value=Cases (15 columns into 'Case type' and 'Cases')
- plan: map_values: column=Case type, map={'Recovery Cases - Arms Act': 'Arms Act recovery', 'Recover… (6,324 cells changed)

## Built

- Charts: Cases recorded each month (line); Most recorded case types (top_n); Police units recording the most cases (top_n); Narcotics recovery cases each quarter (line); Robbery, dacoity and kidnapping each quarter (line); Cases by month and year (calendar)
- KPI cards: Cases recorded, Murder cases, Robbery and dacoity cases, Narcotics recovery cases
- Filters: Police unit, Unit type, Case type, Months
- Streamlit dashboard: out\dashboard. Open it: double-click out\dashboard\run_dashboard.bat (Windows) or run: sh out\dashboard\run_dashboard.sh (macOS, Linux).
- One-page site (dashboard and story): out\page\index.html. Open it in a browser.

## Checks

- check_app.py: all passed
- check_page.py: all passed

## Problems on the way

- None.
