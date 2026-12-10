# Run report: Food Prices in Bangladesh

20 November 2026, 21:51 · Harness: bionic-app · Model: gpt-4o

Python 3.13.12 (streamlit 1.59.1, pandas 3.0.1, plotly 6.9.0, pyarrow 25.0.0, openpyxl 3.1.5). 15 commands in 4.0 minutes.

## Request

> use@dashboard_builderskill for the wfp_food_prices_bgd.csv file.

## Data

wfp_food_prices_bgd.csv: 34,490 rows × 16 columns.
- 'date' holds dates stored as text: clean_data.py turns them into dates.
- 'market_id' looks like an ID: use it for labels or counts, not as a measure.
- 'commodity_id' looks like an ID: use it for labels or counts, not as a measure.
- 'unit' has 8 different units (100 KG, KG, L): never add or average values across units. Filter or chart one unit at a time.
- 'priceflag' has values that look like totals or averages (actual,aggregate, aggregate; 9,208 rows) mixed with detail rows. Sums would count them twice: drop them, or keep only them (plan steps 'drop_rows' / 'keep_rows').
- 'currency' has one value only (BDT): it adds no information (plan step 'drop_columns').

## Cleaning

34,490 rows before, 25,282 after. The input file was not changed.
- trim text: 76 text cells trimmed (extra spaces, stray quotes, blanks) in commodity
- dates stored as text: 'date' converted
- plan: drop_rows: column=priceflag, contains=aggregate

## Built

- Charts: Price Trend over Time (line); Average Price by Commodity (bar); Top 10 Commodities (top_n); Price Distribution by Category (stacked_bar)
- KPI cards: Average Price, Distinct Items, Market Count
- Filters: Commodity, Category, Region
- Streamlit dashboard: out\dashboard. Open it: double-click out\dashboard\run_dashboard.bat (Windows) or run: sh out\dashboard\run_dashboard.sh (macOS, Linux).
- One-page site (dashboard and story): out\page\index.html. Open it in a browser.

## Checks

- check_app.py: all passed (WARN no mixed averages: chart 'price_trend' takes the mean of 'price' across 'commodity' values whose typical levels differ a lot (medians 7 to 1,480), so the result mixes different things. Make 'commodity' a select filter (one value at a time), or show 'commodity' on the chart's x axis. | chart 'category_mix' takes the mean of 'price' across 'commodity' values whose typical levels differ a lot (medians 7 to 1,480), so the result mixes different things. Make 'commodity' a select filter (one value at a time), or show 'commodity' on the chart's x axis.)
- check_page.py: all passed

## Warnings

- WARN no mixed averages: chart 'price_trend' takes the mean of 'price' across 'commodity' values whose typical levels differ a lot (medians 7 to 1,480), so the result mixes different things. Make 'commodity' a select filter (one value at a time), or show 'commodity' on the chart's x axis. | chart 'category_mix' takes the mean of 'price' across 'commodity' values whose typical levels differ a lot (medians 7 to 1,480), so the result mixes different things. Make 'commodity' a select filter (one value at a time), or show 'commodity' on the chart's x axis.
- WARNING KPI 'Average Price' takes the mean of 'price' across 'commodity' values whose typical levels differ a lot (medians 7 to 1,480), so the result mixes different things. Make 'commodity' a select filter (one value at a time), or show 'commodity' on the chart's x axis.
- WARNING chart 'category_mix' takes the mean of 'price' across 'commodity' values whose typical levels differ a lot (medians 7 to 1,480), so the result mixes different things. Make 'commodity' a select filter (one value at a time), or show 'commodity' on the chart's x axis.
- WARNING chart 'price_trend' takes the mean of 'price' across 'commodity' values whose typical levels differ a lot (medians 7 to 1,480), so the result mixes different things. Make 'commodity' a select filter (one value at a time), or show 'commodity' on the chart's x axis.

## Problems on the way

- check_app.py: FAIL app runs headless: 'Column not found: None'; FAIL filters can be changed: 'Column not found: None'; 'Column not found: None'; 'Column not found: None' → fixed on a later try
- build_page.py: narrative not found: work\narrative.json → fixed on a later try
