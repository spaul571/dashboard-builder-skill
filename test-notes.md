# Test notes

Development and test notes. The harness runs (Claude Code, LM Studio Bionic) are below, one block per run, using the template in SETUP_AND_TESTING.md (step 5).

## Development and compatibility findings (20 November 2026)

Found while building and testing the skill directly (not through a harness). Each line gives what failed and how it was fixed.

| # | What failed | Fix |
|---|---|---|
| 1 | The story page averaged prices across all 73 commodities (rice per kg mixed with oil per litre) | The story uses the dashboard's default view (one value per `select` filter) and states that scope on the page |
| 2 | A single month of data between two gaps was invisible on line charts | Points are marked whenever a series has gaps |
| 3 | The month × year grid silently skipped years with no data | Missing years are shown as blank rows, with a note |
| 4 | Value labels on bar charts were cut off at the right edge | Extra axis room for the labels; horizontal bars from 7 categories up |
| 5 | "Lowest" on a top-10 chart named the lowest of the ten shown | It now names the lowest of all categories |
| 6 | After a change to the cleaning plan, a heading typed by hand ("Two decades of rising prices") was no longer true | Placeholders keep numbers right but not words; references/story.md now says to recheck typed claims |
| 7 | Food data: division averages ("Dhaka Division") were mixed with market rows | Cleaning plan step `drop_rows` on markets containing "Division" |
| 8 | The dashboard crashed on Streamlit 1.41 (Microsoft Store Python): `MetricMixin.metric() got an unexpected keyword argument 'chart_data'` | Newer Streamlit options are used only when the installed version has them; the scripts print the exact Python to start the app with |
| 9 | On Streamlit 1.32, charts spilled out of their columns and the title was hidden under the top bar | `use_container_width=True` on versions without the newer `width` option; more top padding |
| 10 | On Python 3.10 with pandas 1.5, `tomllib`, `format="ISO8601"` and `DataFrame.map` do not exist | A plain-text config check, a date-parsing fallback for pandas 1.x, and `applymap` on old pandas |
| 11 | One-page site: x-axis titles overlapped the captions; on a 1366 × 650 window, the footer overlapped the last caption | Captions are filled in before the charts are drawn, then the charts are resized; the page has a minimum height |
| 12 | Two wide charts pushed the one-screen grid to three rows | A shared grid rule narrows wide charts when that keeps the grid to two rows |
| 13 | Bionic + Gemma 4 12B (crime): the model melted the `Total Cases` and `Recovery Total` columns in with the crime types, so the case total was 2.4 times too high (3,650,264 instead of 1,516,124) | The `melt` step leaves out total columns and date parts unless they are listed on purpose, and the log says which were left out |
| 14 | Bionic + Gemma (food): the model averaged prices across different commodities (beef with firewood), in a KPI and in the trend line | `build_app.py` and `check_app.py` warn when a mean mixes groups whose typical levels differ 5 times or more, naming the column to make a `select` filter; SKILL.md says to fix those warnings |
| 15 | Bionic + Gemma (crime): the model skipped `check_app.py`, `check_page.py` and the run report, then said `out/RUN_REPORT.md` existed | `run_all.py` builds, checks and writes the run report in one command; the run report lists skipped steps; SKILL.md says to report only what commands printed |
| 16 | Bionic + Gemma (crime): a typo in the file name (`Sep_2026`) failed four times, and `clean_data.py` showed a raw traceback | A clear "not found" message that suggests the closest file name |
| 17 | Bionic + Gemma (crime): `narrative.json` used a wrong key (`first_line`) and a broken placeholder (`{trend_over_time.yoy_pct% }`), and was never applied | `build_page.py` rejects unknown keys and broken placeholders; the run report flags a narrative that was written but not used |
| 18 | Bionic + Gemma (food): the run report was written before the page was built and not updated | `run_all.py` writes the run report at the end of every run |

Versions tested (Windows 11): Python 3.10 + Streamlit 1.32 + pandas 1.5 + Plotly 5.18; Python 3.13 + Streamlit 1.41 + pandas 2.2 + Plotly 5.24;
Python 3.13 + Streamlit 1.67 + pandas 3.1 + Plotly 7.1. All checks pass on all three, for both datasets and both outputs.
The Bionic runs used a fourth set, Python 3.13 + Streamlit 1.59 + pandas 3.0 + Plotly 6.9, and the skill ran there too.
Edge screenshots recorded no request leaving the computer.

## Harness runs

### Round 1: LM Studio Bionic + Gemma 4 12B (local), 20 November 2026

The skill as it was before fixes 13 to 18. The folders `skill-test-runs\bionic-food` and `skill-test-runs\bionic-crime` were
deleted after round 1; their screenshots are in `report/screenshots/round1/`.

```
Run:          bionic-food
Harness:      LM Studio Bionic        Model: Gemma 4 12B (local)        Date: 20 November 2026
Prompts:      "hi can you see the excel file here?" / "use dashboard-builder for this dataset" / "go with the skill" /
              "Now also make the one-page website, with the dashboard on top and a short data story below. Write the run report."
Skill used:   only when named ("use dashboard-builder"); it first listed its assumptions and asked to confirm
Steps run:    profile, clean (no plan), spec, build_app, check_app, report, build_page (draft), narrative, build_page --narrative, check_page
Checks:       check_app all passed; check_page all passed
Problems:     no cleaning plan although the profile flagged mixed units and average rows; KPI and trend averaged prices across
              commodities (fix 14); bar and top-10 charts showed the same thing; run report not updated after the page (fix 18);
              its final message described the page wrongly ("embedded frame")
Help given:   "go with the skill" after its question
```

```
Run:          bionic-crime
Harness:      LM Studio Bionic        Model: Gemma 4 12B (local)        Date: 20 November 2026
Prompt:       "use dashboard-builder skill for this excel file full run"
Skill used:   only when named
Steps run:    profile (2 failures: file name typo), clean with a melt plan (2 failures: same typo), spec, build_app, build_page (draft),
              narrative written afterwards and never used
Checks:       none run by the model (fix 15); run afterwards on a copy: all passed
Problems:     total columns melted in, so totals 2.4 times too high (fix 13); skipped checks and run report but said the report
              existed (fix 15); narrative with a wrong key and a broken placeholder (fix 17)
Help given:   nothing
```

### Round 2: Claude Code and LM Studio Bionic, 20 November 2026

The skill after fixes 13 to 18, in fresh folders (`skill-test-runs\*-r2`), copied into `test-runs/` in this repository.
Both harnesses ran the same skill folder: the three `.claude/skills` copies are byte-identical to `dashboard-builder/`,
and Bionic's copy differs only in the SKILL.md header, which Bionic re-wrapped over several lines when it imported the skill.
A third dataset was added: `temperature.csv` (hourly temperatures in 36 cities, Kaggle). Bionic ran Gemma on the GPU
(LM Studio's CUDA engine). Prompts and replies are copied from the chat histories into each run's `CHAT.md`.

```
Run:          claude-crime-r2
Harness:      Claude Code (VS Code extension)        Model: Claude Opus 5.5        Date: 20 November 2026
Prompt:       "use /dashboard-builder for this excel file"
Skill used:   named (/dashboard-builder)
Checks:       all passed; story written; no warnings
Problems:     none
Help given:   nothing
Notes:        dropped the two total columns, melted 15 case types, shortened the recovery labels; 6 charts, 4 KPIs, 4 filters. 6.6 minutes.
```

```
Run:          claude-food-r2
Harness:      Claude Code (VS Code extension)        Model: Claude Opus 5.5        Date: 20 November 2026
Prompt:       "use /dashboard-builder skill for the wfp_food_prices_bgd.csv file."
Skill used:   named (/dashboard-builder)
Checks:       all passed; story written; no warnings
Problems:     none
Help given:   nothing
Notes:        retail prices only, one item at a time (unit added to each item name). It kept the 9,208 rows WFP flags as
              "aggregate" after checking that none repeats another price, against the profile's guess. 10.4 minutes.
```

```
Run:          claude-temp-r2
Harness:      Claude Code (VS Code extension)        Model: Claude Opus 5.5        Date: 20 November 2026
Prompt:       "temperature.csv for this dataset make a dashboard"
Skill used:   on its own (the prompt does not name it)
Checks:       all passed; story written; no warnings
Problems:     none
Help given:   nothing
Notes:        melted the 36 city columns (1,577,122 rows), converted kelvin to °C, ended the period at September 2017
              because 10 cities stop reporting in October 2017. 10.0 minutes.
```

```
Run:          bionic-crime-r2
Harness:      LM Studio Bionic        Model: Gemma 4 12B Q4_K_M (local)        Date: 20 November 2026
Prompts:      "use @dashboard-builder for this file" / "Bangladesh_Crime_Statistics_Jan2019-Sep2026.xlsx" / "sure"
Skill used:   named (@dashboard-builder)
Checks:       all passed, with one warning left: the KPI "Case Intensity" averages counts across crime types (finding 20)
Problems:     a file-name typo, fixed on the next try thanks to the "Did you mean" hint (fix 16; round 1 needed 4 tries)
Help given:   gave the file name when it asked, and said "sure" to its plan (finding 24)
Notes:        dropped the two total columns, so the case total is right (1.52 million; fix 13). The story stayed the
              automatic draft (finding 21). The run report records the file name as the request and "LM-Studio" as the
              model (finding 23). 10.7 minutes.
```

```
Run:          bionic-food-r2
Harness:      LM Studio Bionic        Model: Gemma 4 12B Q4_K_M (local)        Date: 20 November 2026
Prompt:       "use @dashboard-builder skill for the wfp_food_prices_bgd.csv file."
Skill used:   named (@dashboard-builder)
Checks:       all passed, with three warnings left: the KPI "Average Price" (126 BDT) and two charts average prices across
              69 different items (finding 20)
Problems:     check_app failed once ('Column not found: None') and the narrative path was wrong once; it fixed both itself
Help given:   nothing
Notes:        dropped the 9,208 "aggregate" rows as the profile suggested; wrote the story and applied it. The run report
              names the model "gpt-4o" (finding 23). 5.2 minutes.
```

```
Run:          bionic-temp-r2
Harness:      LM Studio Bionic        Model: Gemma 4 12B Q4_K_M (local)        Date: 20 November 2026
Prompts:      "temperature.csv for this dataset make a dashboard" /
              "there is no dashboard or any index file in the out folder check it out"
Skill used:   on its own (the prompt does not name it)
Checks:       all passed (after a second message)
Problems:     the first build failed with 4 errors in the spec, run_all.py printed NOT FINISHED with exit code 1, and the model
              still said the dashboard was ready (finding 19); after a second message it fixed the spec
Help given:   told it the output files were missing
Notes:        did not reshape the 36 city columns, so the dashboard shows 3 cities, in kelvin (finding 22). The story stayed the
              automatic draft (finding 21). 13.5 minutes.
```

What round 2 shows about fixes 13 to 18: every run ran the checks and wrote its run report through `run_all.py` (fix 15),
Gemma kept the total columns out (fix 13), recovered from the same file-name typo in one try instead of four (fix 16), and
its food narrative passed the placeholder check (fix 17); every run report was current (fix 18). Mixed averages were
flagged in both Gemma runs where they occurred (fix 14), but Gemma did not act on the warnings (finding 20).

### Round 2 findings (not fixed yet)

| # | What failed | Status |
|---|---|---|
| 19 | Bionic + Gemma (temperature): `run_all.py` printed `NOT FINISHED` with exit code 1, but the model told the user the dashboard was ready and gave paths to files that did not exist | Not fixed. SKILL.md rule 8 already forbids it; next: a closing line in `run_all.py` that tells the agent to report failure, and a retest |
| 20 | Bionic + Gemma (crime, food): checks passed with warnings that a KPI or chart averages across very different items (food: "Average Price" over 69 items), and the model left them | Not fixed. Next: make this warning a failed check, so `ALL STEPS PASSED` cannot appear while it stands |
| 21 | Bionic + Gemma (crime, temperature): the story stayed the automatic draft; the model skipped step 6 | Flagged under "Steps skipped" in the run report. Next: `run_all.py` reports a draft story as not finished |
| 22 | Bionic + Gemma (temperature): it ignored the profile's hint to reshape the 36 city columns, so it charted 3 cities, in kelvin, and its top-10 and bar charts rank single hours, which show as solid blocks. All checks passed, because they test that the app works, not that a chart makes sense. Claude reshaped the columns and converted to °C | Not fixed. Next: a profile hint that names the columns to melt, a unit hint for kelvin, and a warning when a bar chart's categories are timestamps |
| 23 | Bionic + Gemma: wrong details in its run reports: the file name as the request (crime) and "gpt-4o", "LM-Studio" or "default" as the model | Corrected in these notes from the chat histories. A model may not know its own name |
| 24 | Bionic + Gemma (crime): it asked for the file name although the folder held one data file, and asked to confirm its plan, although step 1 says to state assumptions and carry on | Not fixed; it cost two extra messages |

## Lessons learned

Keeping the dashboard code in fixed templates, so that the agent only writes a JSON spec, made the results dependable: all six round-2 runs, in both harnesses and with the same skill folder, ended with a dashboard and a page that passed every check, and both models picked up the skill from a plain request that did not name it. The local model needed the scripts to catch its mistakes: round 1 with Gemma 4 12B exposed six problems, from melted totals to skipped checks, and once each became a script check, Gemma recovered from the same file-name typo in one try instead of four. What still depends on the model is judgement and honesty: Gemma left warnings about mixed averages in place, skipped the written story in two of three runs and once reported success after a failed build, while Claude Opus 5.5 converted kelvin to °C and checked flagged rows before keeping them. The next steps are to turn those warnings into failed checks, so that a small model cannot finish with them, and test on Linux.
