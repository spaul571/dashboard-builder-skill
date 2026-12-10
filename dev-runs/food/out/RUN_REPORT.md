# Run report: Bangladesh food prices

20 November 2026, 21:01 · Harness: direct run of the scripts (no agent) · Model: none

Python 3.13.12 (streamlit 1.67.0, pandas 3.1.1, plotly 7.1.0, pyarrow 26.0.1, openpyxl 3.1.5). 10 commands in 339.7 minutes.

## Request

> dev regression

## Data

wfp_food_prices_bgd.csv: 34,490 rows × 16 columns.
- 'date' holds dates stored as text: clean_data.py turns them into dates.
- 'market_id' looks like an ID: use it for labels or counts, not as a measure.
- 'commodity_id' looks like an ID: use it for labels or counts, not as a measure.
- 'unit' has 8 different units (100 KG, KG, L): never add or average values across units. Filter or chart one unit at a time.
- 'priceflag' has values that look like totals or averages (actual,aggregate, aggregate; 9,208 rows) mixed with detail rows. Sums would count them twice: drop them, or keep only them (plan steps 'drop_rows' / 'keep_rows').
- 'currency' has one value only (BDT): it adds no information (plan step 'drop_columns').

## Cleaning

34,490 rows before, 20,519 after. The input file was not changed.
- trim text: 76 text cells trimmed (extra spaces, stray quotes, blanks) in commodity
- dates stored as text: 'date' converted
- plan: keep_rows: column=pricetype, in=['Retail']
- plan: drop_rows: column=priceflag, contains=aggregate
- plan: drop_rows: column=market, contains=Division
- plan: drop_columns: columns=['currency', 'market_id', 'commodity_id', 'latitude', 'long…
- plan: rename: columns={'admin1': 'division', 'admin2': 'district', 'price': 'pric…

## Built

- Charts: Average retail price by month (line); Average price by division (bar); Ten most expensive markets (top_n); Spread of prices in each division (box); Average price by month and year (calendar)
- KPI cards: Average price, Markets, Price reports
- Filters: Commodity, Division, Months
- Streamlit dashboard: out\dashboard. Open: "F:\Projects\DataVisualizationSkill\.venv\Scripts\python.exe" -m streamlit run "out\dashboard\app.py" --server.headless true
- One-page site (dashboard and story): out\page\index.html. Open it in a browser.

## Checks

- check_app.py: all passed
- check_page.py: all passed

## Problems on the way

- None.
