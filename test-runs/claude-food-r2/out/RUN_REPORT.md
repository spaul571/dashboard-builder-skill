# Run report: Bangladesh food prices

20 November 2026, 23:03 · Harness: Claude Code (VS Code extension) · Model: Claude Opus 5.5 (claude-opus-5-5)

Python 3.13.12 (streamlit 1.59.1, pandas 3.0.1, plotly 6.9.0, pyarrow 25.0.0, openpyxl 3.1.5). 15 commands in 9.1 minutes.

## Request

> use /dashboard-builder skill for the wfp_food_prices_bgd.csv file.

## Data

wfp_food_prices_bgd.csv: 34,490 rows × 16 columns.
- 'date' holds dates stored as text: clean_data.py turns them into dates.
- 'market_id' looks like an ID: use it for labels or counts, not as a measure.
- 'commodity_id' looks like an ID: use it for labels or counts, not as a measure.
- 'unit' has 8 different units (100 KG, KG, L): never add or average values across units. Filter or chart one unit at a time.
- 'priceflag' has values that look like totals or averages (actual,aggregate, aggregate; 9,208 rows) mixed with detail rows. Sums would count them twice: drop them, or keep only them (plan steps 'drop_rows' / 'keep_rows').
- 'currency' has one value only (BDT): it adds no information (plan step 'drop_columns').

## Cleaning

34,490 rows before, 33,623 after. The input file was not changed.
- trim text: 76 text cells trimmed (extra spaces, stray quotes, blanks) in commodity
- dates stored as text: 'date' converted
- plan: keep_rows: column=pricetype, in=['Retail']
- plan: drop_columns: columns=['currency']
- plan: rename: columns={'admin1': 'division', 'admin2': 'district'}
- plan: map_values: column=district, map={"Cox'S Bazar": "Cox's Bazar"} (3,501 cells changed)
- plan: map_values: column=market, map={'Cox`s Bazar Sadar': "Cox's Bazar Sadar"} (1,351 cells changed)
- plan: map_values: column=commodity, map={'Apples (royal gala)': 'Apples (royal gala), per kg', 'Ban… (33,623 cells changed)

## Built

- Charts: Retail price over time (line); Median price by division and year (heatmap); Most expensive markets in 2025 (top_n); Price spread by division in 2025 (box); Median price by month and year (calendar)
- KPI cards: Median price, Median price in US dollars, Markets, Price records
- Filters: Item (price per unit), Division, Months
- Streamlit dashboard: out\dashboard. Open it: double-click out\dashboard\run_dashboard.bat (Windows) or run: sh out\dashboard\run_dashboard.sh (macOS, Linux).
- One-page site (dashboard and story): out\page\index.html. Open it in a browser.

## Checks

- check_app.py: all passed
- check_page.py: all passed

## Problems on the way

- None.
