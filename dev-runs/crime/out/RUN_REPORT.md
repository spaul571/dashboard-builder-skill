# Run report: Bangladesh crime cases

20 November 2026, 21:00 · Harness: direct run of the scripts (no agent) · Model: none

Python 3.13.12 (streamlit 1.67.0, pandas 3.1.1, plotly 7.1.0, pyarrow 26.0.1, openpyxl 3.1.5). 10 commands in 339.7 minutes.

## Request

> dev regression

## Data

Bangladesh_Crime_Statistics_Jan2019-Sep2026.xlsx: 1,581 rows × 22 columns.
- 17 number columns: if they measure the same thing (for example one column per crime type), reshape them into long form with plan step 'melt' to chart and filter them together. Leave out columns that are totals of the others.
- 'Recovery Total', 'Total Cases' look like totals of other columns: never add them to those columns.

## Cleaning

1,581 rows before, 23,715 after. The input file was not changed.
- plan: drop_columns: columns=['Recovery Total', 'Total Cases', 'Year', 'Month']
- plan: melt: id_columns=['Month Tag', 'Police Unit', 'Unit Type'], name=Crime type, value=Cases (15 columns into 'Crime type' and 'Cases')
- plan: map_values: column=Crime type, map={'Recovery Cases - Arms Act': 'Arms Act (recovery)', 'Recov… (6,324 cells changed)
- plan: rename: columns={'Month Tag': 'Month'}

## Built

- Charts: Cases per month (line); Police units with the most cases (top_n); Crime mix by year (stacked_bar); Cases by unit and crime type (heatmap); Cases by month and year (calendar)
- KPI cards: Cases, Murder share, Police units
- Filters: Crime type, Unit Type, Months
- Streamlit dashboard: out\dashboard. Open: "F:\Projects\DataVisualizationSkill\.venv\Scripts\python.exe" -m streamlit run "out\dashboard\app.py" --server.headless true
- One-page site (dashboard and story): out\page\index.html. Open it in a browser.

## Checks

- check_app.py: all passed
- check_page.py: all passed

## Problems on the way

- None.
