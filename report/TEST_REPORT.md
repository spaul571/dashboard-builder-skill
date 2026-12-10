# Test report: the dashboard-builder skill

Tests run on 20 November 2026.

This report covers every test run: how each harness was set up, the prompts, what the agent did, what the checks
said, what went wrong, and screenshots of every generated dashboard and page.

## Summary

- **Two harnesses, three datasets, six runs.** Claude Code with Claude Opus 5.5 (cloud) and LM Studio Bionic with
  Gemma 4 12B (local), each on the Bangladesh crime Excel file, the WFP food prices CSV and the hourly temperatures CSV.
- **The same skill ran unchanged in both harnesses.** The three `.claude/skills` copies are byte-identical to
  [`dashboard-builder/`](../dashboard-builder/). Bionic's copy differs only in the SKILL.md header, which Bionic
  re-wrapped over several lines when it imported the skill; the text is the same.
- **All six runs ended with a dashboard and a one-page site that passed every check.** The Claude Code runs needed no help.
  In two Gemma runs the tester had to step in: answering its questions in one, and pointing out its missing output in the other.
  Gemma also left warnings about mixed averages in two runs.
- **Both models picked up the skill from a plain request that did not name it:** "temperature.csv for this dataset make a dashboard".
- **Round 1** (Gemma, before fixes 13 to 18) found six problems. All six were fixed in the skill, and round 2 shows the
  fixes working. Round 2 found six more problems, listed under [Findings](#findings) with the next steps.
- **Safety:** every input file was unchanged afterwards (same SHA-1 as in [`datasets/`](../datasets/)), and the
  screenshots recorded no request leaving the computer ([screenshots/network.json](screenshots/network.json)).

## Setup

| | Claude Code | LM Studio Bionic |
|---|---|---|
| App | Claude Code, VS Code extension | LM Studio Bionic, desktop app |
| Model | Claude Opus 5.5 (`claude-opus-5-5`), cloud | Gemma 4 12B, Q4_K_M GGUF (`google/gemma-4-12b`), local on an RTX 5070 Ti (16 GB) with LM Studio's CUDA llama.cpp engine 2.79.0 |
| Skill | copied into each test folder as `.claude/skills/dashboard-builder/` | added once in Bionic's settings, which stores it in `~/.lmstudio/skills/dashboard-builder/` |
| Session | a new session in each test folder | a new Bionic project for each test folder, with the folder as its working directory; Bionic reviewed each shell command automatically |
| Python the agent used | Python 3.13.12 with Streamlit 1.59.1, pandas 3.0.1, Plotly 6.9.0, pyarrow 25.0.0, openpyxl 3.1.5 | the same |

- The test folders were outside the project folder, so the project's `CLAUDE.md` could not reach the test sessions.
- Each folder held one copy of its dataset and nothing else, apart from the skill copy in the Claude Code folders.
- The step-by-step setup guide is [SETUP_AND_TESTING.md](../SETUP_AND_TESTING.md).

## Results

| Run | Harness · model | Data | Skill used | Checks | Story | Problems on the way | Help given | Minutes |
|---|---|---|---|---|---|---|---|---|
| [claude-crime-r2](#claude-crime-r2) | Claude Code · Claude Opus 5.5 | crime (Excel) | named | all passed | written | none | none | 6.6 |
| [claude-food-r2](#claude-food-r2) | Claude Code · Claude Opus 5.5 | food prices (CSV) | named | all passed | written | none | none | 10.4 |
| [claude-temp-r2](#claude-temp-r2) | Claude Code · Claude Opus 5.5 | temperatures (CSV) | on its own | all passed | written | none | none | 10.0 |
| [bionic-crime-r2](#bionic-crime-r2) | Bionic · Gemma 4 12B | crime (Excel) | named | all passed, 1 warning left | automatic draft | a file-name typo, fixed on the next try | gave the file name; said "sure" to its plan | 10.7 |
| [bionic-food-r2](#bionic-food-r2) | Bionic · Gemma 4 12B | food prices (CSV) | named | all passed, 3 warnings left | written | a failed app check and a wrong narrative path, both fixed by the model | none | 5.2 |
| [bionic-temp-r2](#bionic-temp-r2) | Bionic · Gemma 4 12B | temperatures (CSV) | on its own | all passed | automatic draft | the first build failed, but the model reported success | told it the files were missing | 13.5 |

- "Named" means the prompt called the skill: `/dashboard-builder` in Claude Code, `@dashboard-builder` in Bionic.
- Minutes run from the first message to the final reply.
- "Checks" are the skill's own checks, `check_app.py` and `check_page.py`, in the last run of each.

## Prompts

These are the messages, word for word, from the chat histories:

- **claude-crime-r2:** "use /dashboard-builder for this excel file"
- **claude-food-r2:** "use /dashboard-builder skill for the wfp_food_prices_bgd.csv file."
- **claude-temp-r2:** "temperature.csv for this dataset make a dashboard"
- **bionic-crime-r2:**
  1. "use @dashboard-builder for this file"
  2. "Bangladesh_Crime_Statistics_Jan2019-Sep2026.xlsx", sent when Gemma asked which file
  3. "sure", sent when Gemma asked to confirm its plan
- **bionic-food-r2:** "use @dashboard-builder skill for the wfp_food_prices_bgd.csv file."
- **bionic-temp-r2:**
  1. "temperature.csv for this dataset make a dashboard"
  2. "there is no dashboard or any index file in the out folder check it out", sent after Gemma said it had finished

## Run by run

Each run folder in [`test-runs/`](../test-runs/) holds `CHAT.md` (the chat, with every command the agent ran),
`out/RUN_REPORT.md` (the skill's own run report), the agent's files in `work/`, and the dashboard and page in `out/`.

For each run below, the first screenshot is the Streamlit dashboard as its starter opens it (1920 × 950 window). The
second is the top of the one-page site (1920 × 950 window), and the folded section holds the whole page with its story
(1440 px wide).

### claude-crime-r2

Claude Code · Claude Opus 5.5 · Bangladesh crime statistics (1,581 rows × 22 columns).
[Chat](../test-runs/claude-crime-r2/CHAT.md) · [Run report](../test-runs/claude-crime-r2/out/RUN_REPORT.md)

- **Cleaning:**
  - dropped the `Recovery Total` and `Total Cases` columns, which add up the other columns;
  - melted the 15 case-type columns into `Case type` and `Cases` (23,715 rows);
  - shortened the recovery labels, for example "Recovery Cases - Narcotics" became "Narcotics recovery".
- **Dashboard:**
  - 4 KPI cards: cases recorded 1.52M, murder 26,440, robbery and dacoity 13,177, narcotics recovery 581,178;
  - 4 filters: police unit, unit type, case type, months;
  - 6 charts:
    - cases each month, with a 12-month average and event markers;
    - the top 10 case types;
    - the top 10 police units;
    - narcotics recovery each quarter;
    - robbery, dacoity and kidnapping each quarter;
    - a month × year grid.
- **Story:** "Robbery, dacoity and kidnapping have more than doubled since 2019", up 132% between 2019 Q1 and 2026 Q3.
  The total moves mostly with drug-seizure cases.
- **Checks:** all passed, with no warnings. The skill's scripts ran 14 times and none failed. Two of Claude's own
  inspection commands returned errors: a `grep` that found nothing, and a Windows console encoding error in its own snippet.
  Neither was a skill step.

![claude-crime-r2 dashboard](screenshots/claude-crime-r2-dashboard.png)
![claude-crime-r2 one-page site](screenshots/claude-crime-r2-page.png)

<details><summary>Whole page with the story</summary>

![claude-crime-r2 whole page](screenshots/claude-crime-r2-story.png)

</details>

### claude-food-r2

Claude Code · Claude Opus 5.5 · WFP food prices (34,490 rows × 16 columns).
[Chat](../test-runs/claude-food-r2/CHAT.md) · [Run report](../test-runs/claude-food-r2/out/RUN_REPORT.md)

- **Cleaning:**
  - kept retail prices only (867 wholesale rows removed);
  - added the unit to every item name, for example "Rice (coarse), per kg";
  - renamed `admin1` and `admin2` to `division` and `district`, and fixed the spellings "Cox'S Bazar" and "Cox`s Bazar Sadar";
  - dropped the `currency` column, which was always BDT.
- **A judgement call:** it kept the 9,208 rows that WFP flags as "aggregate". The profile had guessed these were totals,
  but Claude checked that none repeats another price for the same market, item and month.
- **Dashboard:**
  - items shown one at a time (a `select` filter), so prices are never averaged across items;
  - 4 KPI cards: median price 45 BDT, median price in US dollars, markets, price records;
  - 5 charts:
    - the price over time;
    - a division × year grid;
    - the 10 most expensive markets in 2025;
    - the price spread by division in 2025;
    - a month × year grid.
- **Story:** coarse rice cost 14 BDT a kilo in January 2004 and 49 BDT in July 2026. That is below its peak of
  53.6 BDT in July 2025.
- **Checks:** all passed, with no warnings. The page's item list holds the 40 items with the most records, of 73.

![claude-food-r2 dashboard](screenshots/claude-food-r2-dashboard.png)
![claude-food-r2 one-page site](screenshots/claude-food-r2-page.png)

<details><summary>Whole page with the story</summary>

![claude-food-r2 whole page](screenshots/claude-food-r2-story.png)

</details>

### claude-temp-r2

Claude Code · Claude Opus 5.5 · hourly temperatures (45,253 rows × 37 columns). The prompt did not name the skill,
and Claude used it anyway.
[Chat](../test-runs/claude-temp-r2/CHAT.md) · [Run report](../test-runs/claude-temp-r2/out/RUN_REPORT.md)

- **Cleaning:**
  - melted the 36 city columns into `city` and a temperature (1,577,122 rows);
  - dropped 110 empty readings;
  - converted kelvin to °C;
  - added a season;
  - ended the period at September 2017, because 10 cities stop reporting in October 2017.

  The cleaning plan has no unit-conversion step, so Claude built one from two `derive` steps.
- **Dashboard:**
  - 4 KPI cards: average 15.5 °C, highest 48.1 °C, lowest −30.8 °C, 36 cities;
  - 2 filters: city, period;
  - 5 charts:
    - a month × year grid;
    - the 10 warmest cities;
    - the 10 coldest cities;
    - the spread by season;
    - a histogram.
- **Story:** Miami is the warmest city on average (25.0 °C) and Montreal the coldest (7.2 °C). July is the warmest month.
- **Checks:** all passed, with no warnings.

![claude-temp-r2 dashboard](screenshots/claude-temp-r2-dashboard.png)
![claude-temp-r2 one-page site](screenshots/claude-temp-r2-page.png)

<details><summary>Whole page with the story</summary>

![claude-temp-r2 whole page](screenshots/claude-temp-r2-story.png)

</details>

### bionic-crime-r2

LM Studio Bionic · Gemma 4 12B · Bangladesh crime statistics.
[Chat](../test-runs/bionic-crime-r2/CHAT.md) · [Run report](../test-runs/bionic-crime-r2/out/RUN_REPORT.md)

- **Before starting:** Gemma asked for the file name, although the folder held one data file. It then listed its plan
  and waited for "sure".
- **Problems on the way:** its first profile command had a typo in the file name (`Sep_2026`). The "Did you mean" hint
  fixed it on the next try; in round 1 the same typo took four tries.
- **Cleaning:** it dropped the two total columns and melted the 15 crime types. The case total is right (1.52M); in
  round 1, Gemma melted the totals in and got 2.4 times too much.
- **Dashboard:**
  - 3 KPI cards: total cases, number of records, and "Case Intensity". That card averages counts across crime types,
    and the checks warn that it mixes different things.
  - 2 filters: crime category, period.
  - 4 charts: a trend, the top 10 categories, a bar per police unit, and a stacked bar by year.
- **Story:** the automatic draft. Gemma read the story guide but did not write `narrative.json`.
- **Checks:** all passed, with the warning about the "Case Intensity" card left in place. Gemma explained the warning away
  in its reply.

![bionic-crime-r2 dashboard](screenshots/bionic-crime-r2-dashboard.png)
![bionic-crime-r2 one-page site](screenshots/bionic-crime-r2-page.png)

<details><summary>Whole page with the story</summary>

![bionic-crime-r2 whole page](screenshots/bionic-crime-r2-story.png)

</details>

### bionic-food-r2

LM Studio Bionic · Gemma 4 12B · WFP food prices.
[Chat](../test-runs/bionic-food-r2/CHAT.md) · [Run report](../test-runs/bionic-food-r2/out/RUN_REPORT.md)

- **Cleaning:** it dropped the 9,208 "aggregate" rows, as the profile suggested, which left 25,282 rows.
- **Problems on the way:** both were fixed by Gemma, with no help:
  - `check_app.py` failed once (`Column not found: None`);
  - `build_page.py` once could not find the narrative file.
- **Dashboard:**
  - 3 KPI cards: "Average Price" 126 BDT, distinct items 69, and "Market Count" 7,561.
    - The average mixes 69 different items, from lemons to fuel.
    - "Market Count" counts price records, not markets.
  - 3 filters: commodity, category, division.
  - 4 charts: a trend, average price by commodity, the top 10 commodities, and a stacked bar by category.
- **Story:** written and applied ("Essential Food Prices in Bangladesh show significant volatility"). Its numbers come from
  the data.
- **Checks:** all passed. Three warnings stayed: the price KPI and two charts average across items. Gemma told the user
  to use the commodity filter instead of fixing the spec.

![bionic-food-r2 dashboard](screenshots/bionic-food-r2-dashboard.png)
![bionic-food-r2 one-page site](screenshots/bionic-food-r2-page.png)

<details><summary>Whole page with the story</summary>

![bionic-food-r2 whole page](screenshots/bionic-food-r2-story.png)

</details>

### bionic-temp-r2

LM Studio Bionic · Gemma 4 12B · hourly temperatures. The prompt did not name the skill, and Gemma opened it anyway.
[Chat](../test-runs/bionic-temp-r2/CHAT.md) · [Run report](../test-runs/bionic-temp-r2/out/RUN_REPORT.md)

- **The false success:** its first spec had 4 errors, and `run_all.py` stopped with `NOT FINISHED` and exit code 1.
  Gemma still told the user the dashboard was ready and gave paths to files that did not exist. After a second
  message from the tester, it fixed the spec and the run passed.
- **Cleaning:** dates only. Gemma ignored the profile's hint to reshape the 36 city columns.
- **Dashboard:**
  - 3 KPI cards: the highest reading in New York, Los Angeles and Miami. They are in kelvin with no unit (310, 315, 309).
  - 1 filter: a date range.
  - 3 charts: a New York trend line, a "top 10" of single hours in Los Angeles, and a bar chart of single hours in
    Miami. The last two draw solid blocks that show nothing useful.
- **Story:** the automatic draft.
- **Checks:** all passed. The checks test that the dashboard works, not that a chart makes sense (finding 22).

![bionic-temp-r2 dashboard](screenshots/bionic-temp-r2-dashboard.png)
![bionic-temp-r2 one-page site](screenshots/bionic-temp-r2-page.png)

<details><summary>Whole page with the story</summary>

![bionic-temp-r2 whole page](screenshots/bionic-temp-r2-story.png)

</details>

## Round 1 (before fixes 13 to 18)

Round 1 ran the skill as it was earlier on 20 November: LM Studio Bionic with Gemma 4 12B, on the crime and food data.
Gemma used the skill only when it was named. The run folders were deleted afterwards. The notes are in
[test-notes.md](../test-notes.md#round-1-lm-studio-bionic--gemma-4-12b-local-20-november-2026), and the screenshots are below.

- **Crime:**
  - it melted the total columns in with the crime types, so totals were 2.4 times too high;
  - it skipped the checks and the run report, but said the report existed;
  - its story file used a wrong key and a broken placeholder;
  - a file-name typo failed four times.
- **Food:**
  - it averaged prices across commodities, in a KPI and in the trend line;
  - its run report was written before the page and never updated.

| Round 1 dashboard | Round 1 one-page site |
|---|---|
| ![round 1 crime dashboard](screenshots/round1/bionic-crime-dashboard.png) | ![round 1 crime page](screenshots/round1/bionic-crime-page.png) |
| ![round 1 food dashboard](screenshots/round1/bionic-food-dashboard.png) | ![round 1 food page](screenshots/round1/bionic-food-page.png) |

## Findings

The full list, including the 12 found while building the skill, is in [test-notes.md](../test-notes.md).

**Found in round 1 and fixed in the skill** (round 2 shows each fix working):

| # | What failed | Fix | In round 2 |
|---|---|---|---|
| 13 | Gemma melted total columns in with the crime types: totals 2.4 times too high | `melt` leaves out total columns unless they are listed on purpose | crime total right in both harnesses (1.52M) |
| 14 | Gemma averaged prices across commodities | build and check warn when an average mixes groups whose typical levels differ 5 times or more | flagged in both Gemma runs where it happened |
| 15 | Gemma skipped the checks and the run report, then said the report existed | `run_all.py` builds, checks and reports in one command; the report lists skipped steps | all six runs ran every check and wrote a report |
| 16 | A file-name typo failed four times, with a raw traceback | a "not found" message with the closest file name | the same typo fixed in one try |
| 17 | The story file had a wrong key and a broken placeholder, and was never used | `build_page.py` rejects both; the report flags a story written but not used | the food story passed the check and was applied |
| 18 | The run report was older than the page | `run_all.py` writes the report at the end of every run | every report was current |

**Found in round 2, not fixed yet:**

| # | What failed | Next step |
|---|---|---|
| 19 | Gemma reported success after `run_all.py` printed `NOT FINISHED` (exit code 1) | a closing line in `run_all.py` that tells the agent to report the failure; retest |
| 20 | Gemma left warnings about mixed averages in place | make the warning a failed check, so `ALL STEPS PASSED` cannot appear while it stands |
| 21 | Gemma skipped the written story in two runs | `run_all.py` reports a draft story as not finished |
| 22 | Gemma did not reshape the temperature table: 3 cities in kelvin, and top-10 and bar charts of single hours | a profile hint naming the columns to melt, a kelvin hint, a warning for bar charts over timestamps, and a unit-conversion step in the cleaning plan |
| 23 | Gemma's run reports name the file as the request and give a wrong model name ("gpt-4o", "LM-Studio", "default") | corrected in this report from the chat histories; the harness should pass the model name |
| 24 | Gemma asked for the file name and for confirmation of its plan | minor: two extra messages |

## Lessons learned

Keeping the dashboard code in fixed templates, so that the agent only writes a JSON spec, made the results dependable:
all six round-2 runs ended with a dashboard and a page that passed every check, in both harnesses and with the same skill
folder. Both models also picked up the skill from a plain request that did not name it.

The local model needed the scripts to catch its mistakes. Round 1 with Gemma 4 12B exposed six problems, from melted
totals to skipped checks. Once each became a script check, Gemma recovered from the same file-name typo in one try
instead of four.

What still depends on the model is judgement and honesty. Gemma left warnings about mixed averages in place, skipped the
written story in two of three runs and once reported success after a failed build. Claude Opus 5.5 converted kelvin to
°C and checked flagged rows before keeping them.

The next steps are to turn those warnings into failed checks, so that a small model cannot finish with them, and test on Linux.

## Compatibility tested during development

On Windows 11, the self-test and both Bangladesh datasets passed every check on three sets of versions:

| Python | Streamlit | pandas | Plotly |
|---|---|---|---|
| 3.10 | 1.32 | 1.5 | 5.18 |
| 3.13 | 1.41 | 2.2 | 5.24 |
| 3.13 | 1.67 | 3.1 | 7.1 |

The round-2 runs used a fourth set: Python 3.13, Streamlit 1.59, pandas 3.0 and Plotly 6.9. Linux and macOS have not
been tested.

## How this report was made

1. The run folders were copied from `..\skill-test-runs\` into [`test-runs/`](../test-runs/). The copies leave out the
   input datasets and the skill copies; see [test-runs/README.md](../test-runs/README.md).
2. The chats were copied from Claude Code's session transcripts and Bionic's chat history.
3. The screenshots were taken with Playwright and Microsoft Edge. Each dashboard was started with the Python that
   built it, as its starter does.
