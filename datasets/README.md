# Test datasets

These are copies. Never edit them: the skill must leave its input unchanged.

## 1. Bangladesh crime statistics (`bangladesh-crime/`)

- `Bangladesh_Crime_Statistics_Jan2019-Sep2026.xlsx`: monthly case counts reported by Bangladesh Police Headquarters, January 2019 to September 2026. The "Merged Data" sheet has 1,581 rows (93 months × 17 police units), with one column per crime type. The "Sources" and "Notes" sheets give the PDF behind each month and the footnotes.
- `bgd_adm1.geojson`: Bangladesh division boundaries, from geoBoundaries (ADM1, CC0), for maps.
- Source: Bangladesh Police Headquarters, Crime Statistics, https://www.police.gov.bd/en/january_2020. Merged from the monthly PDFs in the bangladesh-crime-viz project, https://github.com/spaul571/bangladesh-crime-viz.
- Copied from the bangladesh-crime-viz repository (tag v2.4) on 20 November 2026; the description line on the Notes sheet was reworded later, and the data sheets are unchanged. SHA-1 of the Excel file: `e15018f521ee3909fa9a4ee699a298119eff8050`; of the GeoJSON file: `cee6838b220b6d96f664b0b5e6258c185011b68f`.

## 2. Bangladesh food prices (`wfp-food-prices-bd/`)

- `wfp_food_prices_bgd.csv`: retail and wholesale food prices in Bangladesh markets, July 1998 to September 2026,
  34,490 rows × 16 columns (date, division, district, market, commodity, unit, price type, price in BDT and USD).
  It mixes market rows with division-level averages, several units (KG, L, pieces) and two price types, so it needs cleaning.
- Source: World Food Programme, "Bangladesh - Food Prices", on the Humanitarian Data Exchange (HDX),
  https://data.humdata.org/dataset/wfp-food-prices-for-bangladesh. Licence: CC BY-IGO.
- Downloaded on 20 November 2026 (HDX version of 4 November 2026). SHA-1: `af5d8813ea628c3a0f50f82c07b5f2b5c94d6361`.

## 3. Hourly temperatures in 36 cities (`historical-hourly-weather/`)

- `temperature.csv`: hourly air temperature in kelvin for 30 US and Canadian cities and 6 Israeli cities,
  1 October 2012 to 30 November 2017, 45,253 rows × 37 columns (a `datetime` column and one column per city).
  It is a wide table (one column per city), in kelvin, with gaps where a city has no reading, so it needs reshaping and a unit conversion.
- Source: David Beniaguev, "Historical Hourly Weather Data 2012-2017", Kaggle,
  https://www.kaggle.com/datasets/selfishgene/historical-hourly-weather-data (collected from the OpenWeatherMap API).
  Licence: Open Database License (database) and Database Contents License (contents).
- Used as a third test dataset in round 2 (20 November 2026). SHA-1: `f8888f1b63abb4ce85b9203117a9888ae5fedb42`.
