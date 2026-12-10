# The story on the page

`build_page.py` writes one web page: the dashboard on top (it fits one screen), then the story:
headline, standfirst, one section per chart with its text, a closing line and the data notes.
It needs no server and loads nothing from the web.

## Steps

1. Build a draft and the facts:
   `python SKILL/scripts/build_page.py --data work/clean.parquet --spec work/spec.json --out out/page`
2. Read `out/page/facts.json`. Each chart has facts such as `peak`, `peak_period`, `last`, `yoy_pct`, `top`, `top_share`.
3. Write `work/narrative.json` (shape below). Put numbers in only as placeholders `{chart_id.fact}`,
   `{kpi.kpi_id}` or `{data.key}`. The script fills them in, so every number is computed.
4. Build again with `--narrative work/narrative.json`, then run `python SKILL/scripts/check_page.py out/page`.

The story uses the dashboard's default view: one value for each `select` filter (its `default`), and the
defaults of `multiselect` filters. Set those defaults in the spec to choose what the story is about.

## narrative.json

```json
{
  "headline": "Recorded crime has climbed back above its 2019 level",
  "standfirst": "Police recorded {kpi.cases} from {data.first} to {data.last}.",
  "sections": [
    {"chart": "trend", "heading": "A collapse, then a long climb",
     "text": "The quietest month was {trend.low_period}, with {trend.low}.\n\nSince then the count has risen: {trend.last} in {trend.last_period}, {trend.yoy_pct} on a year earlier."}
  ],
  "closing": "These are recorded cases, not all crimes committed."
}
```

`\n\n` starts a new paragraph. `chart` must be a chart id from the spec; a section without `chart` is text only.

## Facts by chart type

| Type | Facts |
|---|---|
| line | `first`, `first_period`, `last`, `last_period`, `change_pct`, `yoy_pct`, `year_ago`, `peak`, `peak_period`, `low`, `low_period`, `mean`, `periods` |
| bar, top_n | `top`, `top_value`, `second`, `second_value`, `bottom`, `bottom_value`, `groups`, `top_vs_bottom`; for sums and counts also `total`, `top_share`, `top3_share` |
| stacked_bar | `largest_part`, `largest_share`, `parts`, `latest_period`, `latest_largest_part`, `latest_largest_share` |
| histogram | `n`, `mean`, `median`, `q1`, `q3`, `outliers` |
| box | `highest_group`, `highest_median`, `lowest_group`, `lowest_median`, `groups` |
| scatter | `r`, `strength`, `direction`, `n` |
| heatmap | `max_x`, `max_y`, `max_value`, `min_x`, `min_y`, `min_value` |
| calendar | `peak_month`, `peak_month_value`, `low_month`, `low_month_value`, `peak_cell`, `peak_cell_value` |
| `kpi` | one per KPI id, e.g. `{kpi.total_cases}` |
| `data` | `rows`, `first`, `last`, `scope`, `source`, `rows_original`, `rows_removed` |

A fact is missing when the data cannot support it (for example `yoy_pct` without a year of data);
check `facts.json` before using one.

## Writing rules

- Lead with the finding, not the chart: "Rice costs a third more than in 2020", not "This chart shows rice prices".
- One idea per paragraph; two or three sentences per section.
- Name the comparison and the unit: "{trend.yoy_pct} on a year earlier", "{units.top_share} of all cases".
- Do not claim causes the data cannot show. Outside context (an election, a flood) may be named as context only.
- Mention limits the cleaning log shows: gaps, dropped rows, changed coverage.
- Headings are short statements of the finding. No figure numbers, no "Chapter" labels, no recap boxes,
  no byline or reading time, no "charts are interactive" notes.
- Check that typed words still match the facts after any change to the data or the cleaning plan:
  placeholders update themselves, headings and claims do not.
