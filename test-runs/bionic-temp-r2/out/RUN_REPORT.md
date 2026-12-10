# Run report: Global Temperature Trends

20 November 2026, 22:07 · Harness: bionic · Model: default

Python 3.13.12 (streamlit 1.59.1, pandas 3.0.1, plotly 6.9.0, pyarrow 25.0.0, openpyxl 3.1.5). 7 commands in 13.4 minutes.

## Request

> temperature.csv for this dataset make a dashboard

## Data

temperature.csv: 45,253 rows × 37 columns.
- 36 number columns: if they measure the same thing (for example one column per crime type), reshape them into long form with plan step 'melt' to chart and filter them together. Leave out columns that are totals of the others.
- 'datetime' holds dates stored as text: clean_data.py turns them into dates.

## Cleaning

45,253 rows before, 45,253 after. The input file was not changed.
- dates stored as text: 'datetime' converted

## Built

- Charts: New York Trend (line); Los Angeles Peak Moments (top_n); Miami Analysis (bar)
- KPI cards: New York Max, Los Angeles Max, Miami Max
- Filters: Date Range
- Streamlit dashboard: out\dashboard. Open it: double-click out\dashboard\run_dashboard.bat (Windows) or run: sh out\dashboard\run_dashboard.sh (macOS, Linux).
- One-page site (dashboard and story): out\page\index.html. Open it in a browser.

## Checks

- check_app.py: all passed
- check_page.py: all passed (WARN story text: draft made of the automatic captions; write narrative.json for a real story)

## Steps skipped

- the story text is the automatic draft: build_page.py was not run with --narrative

## Warnings

- WARN story text: draft made of the automatic captions; write narrative.json for a real story

## Problems on the way

- build_app.py: chart 'la_peaks': 'x' is missing; KPI 'New York Max': 'column' is missing → fixed on a later try
