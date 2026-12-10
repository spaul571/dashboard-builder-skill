# Run report: Bangladesh Crime Statistics (2019-2026)

20 November 2026, 21:40 · Harness: Bionic · Model: LM-Studio

Python 3.13.12 (streamlit 1.59.1, pandas 3.0.1, plotly 6.9.0, pyarrow 25.0.0, openpyxl 3.1.5). 7 commands in 7.1 minutes.

## Request

> Bangladesh_Crime_Statistics_Jan2019-Sep_2026.xlsx

## Data

Bangladesh_Crime_Statistics_Jan2019-Sep2026.xlsx: 1,581 rows × 22 columns.
- 17 number columns: if they measure the same thing (for example one column per crime type), reshape them into long form with plan step 'melt' to chart and filter them together. Leave out columns that are totals of the others.
- 'Recovery Total', 'Total Cases' look like totals of other columns: never add them to those columns.

## Cleaning

1,581 rows before, 23,715 after. The input file was not changed.
- plan: drop_columns: columns=['Recovery Total', 'Total Cases']
- plan: melt: id_columns=['Month Tag', 'Year', 'Month', 'Police Unit', 'Unit Type'], name=Crime Category, value=Count (15 columns into 'Crime Category' and 'Count')

## Built

- Charts: Trend of Crime Cases Over Time (line); Top 10 Crime Categories (top_n); Crime Volume by Police Unit (bar); Distribution of Crime Categories Over Time (stacked_bar)
- KPI cards: Total Cases, Reported Records, Case Intensity
- Filters: Crime Category, Reporting Period
- Streamlit dashboard: out\dashboard. Open it: double-click out\dashboard\run_dashboard.bat (Windows) or run: sh out\dashboard\run_dashboard.sh (macOS, Linux).
- One-page site (dashboard and story): out\page\index.html. Open it in a browser.

## Checks

- check_app.py: all passed (WARN no mixed averages: KPI 'Case Intensity' takes the mean of 'Count' across 'Crime Category' values whose typical levels differ a lot (medians 1 to 338), so the result mixes different things. Make 'Crime Category' a select filter (one value at a time), or show 'Crime Category' on the chart's x axis.)
- check_page.py: all passed (WARN story text: draft made of the automatic captions; write narrative.json for a real story)

## Steps skipped

- the story text is the automatic draft: build_page.py was not run with --narrative

## Warnings

- WARN no mixed averages: KPI 'Case Intensity' takes the mean of 'Count' across 'Crime Category' values whose typical levels differ a lot (medians 1 to 338), so the result mixes different things. Make 'Crime Category' a select filter (one value at a time), or show 'Crime Category' on the chart's x axis.
- WARN story text: draft made of the automatic captions; write narrative.json for a real story
- WARNING KPI 'Case Intensity' takes the mean of 'Count' across 'Crime Category' values whose typical levels differ a lot (medians 1 to 338), so the result mixes different things. Make 'Crime Category' a select filter (one value at a time), or show 'Crime Category' on the chart's x axis.

## Problems on the way

- profile_data.py: data file not found: Bangladesh_Crime_Statistics_Jan2019-Sep_2026.xlsx. Did you mean: Bangladesh_Crime_Statistics_Jan2019-Sep2026.xlsx? → fixed on a later try
