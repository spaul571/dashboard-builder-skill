# Setting up and testing the dashboard-builder skill

This guide explains how to set up the skill on any computer, test it in Claude Code and LM Studio Bionic, take
screenshots of the results, and package the skill as a zip.

## How the pieces fit together

- **The skill** is the folder `dashboard-builder/`. An agent follows its `SKILL.md`. Do not change any file
  inside it between harnesses: the point of the test is that the same skill runs unchanged.
- **Each skill run writes its own run report.** Every script records itself in `work/run_log.jsonl`, and the last
  step of the skill (`report_run.py`) turns that into `out/RUN_REPORT.md`: the request, the data, the cleaning,
  what was built, the check results, and what failed and was fixed on the way.
- **The results of all runs are collected by hand** in `test-notes.md`, and summarised with screenshots in
  `report/TEST_REPORT.md`.

## 1. What you need

- Windows 10 or 11, macOS or Linux.
- Python 3.10 or newer. On Windows, install it from python.org and tick "Add python.exe to PATH".
- The skill: the folder `dashboard-builder/`, or `dashboard-builder.zip` (made by `tools/package.py`).
- The datasets: the folder `datasets/` (the crime Excel file and the food-price CSV, with a README of sources).
- Claude Code, signed in.
- LM Studio with Bionic, and a local model that can call tools, for example gpt-oss-20b (needs about 16 GB of
  GPU memory or enough system memory).
- Only for screenshots: Playwright (`python -m pip install playwright`) and Microsoft Edge. Windows already has
  Edge; elsewhere, run `python -m playwright install chromium`.

## 2. Set up on a new computer

Do these steps in order. The commands are for Windows PowerShell; Linux and macOS differences are noted.

1. Make a working folder, for example `C:\skill-test`, and copy `dashboard-builder` (unzipped) and `datasets` into it.
2. Open a terminal in that folder and create a virtual environment:
   - Windows: `py -m venv .venv`, then `.venv\Scripts\activate`
   - Linux or macOS: `python3 -m venv .venv`, then `source .venv/bin/activate`
3. Install the packages: `python -m pip install -r dashboard-builder/requirements.txt`
4. Check that everything works: `python dashboard-builder/scripts/selftest.py`
   It must print PASS five times and then "The skill works on this computer."
You do not need to tell the agents which Python to use. If the Python an agent picks lacks a package, the scripts
print the exact install command, and every dashboard gets a double-click starter (`run_dashboard.bat`,
`run_dashboard.sh`) that uses the Python that built it. The earlier `chart_data` error came from starting a
dashboard by hand with an older Python; the starter avoids that.

## 3. Put the skill into each harness

| Harness | How |
|---|---|
| Claude Code | Copy `dashboard-builder` into the test folder as `.claude\skills\dashboard-builder\`. Claude Code finds it when the session starts in that folder. |
| LM Studio Bionic | Load the local model. Open Settings → Skills and add the `dashboard-builder` folder. Allow Bionic to run commands, and set the test folder as its working folder. |
| OpenCode (optional) | `.opencode\skills\dashboard-builder\`; it also reads `.claude\skills\`. |
| Codex CLI (optional) | `.agents\skills\dashboard-builder\` (older versions: `~\.codex\skills\`). |

Keep the test folders outside any folder that has a `CLAUDE.md` file. Claude Code also reads `CLAUDE.md` files in
parent folders, which would give the agent extra instructions and spoil the test.

## 4. Prepare the four test folders

| Folder | Harness | Dataset |
|---|---|---|
| `claude-crime` | Claude Code | `Bangladesh_Crime_Statistics_Jan2019-Sep2026.xlsx` |
| `claude-food` | Claude Code | `wfp_food_prices_bgd.csv` |
| `bionic-crime` | LM Studio Bionic | `Bangladesh_Crime_Statistics_Jan2019-Sep2026.xlsx` |
| `bionic-food` | LM Studio Bionic | `wfp_food_prices_bgd.csv` |

- **On the main project computer:** run `.venv\Scripts\python tools\make_test_runs.py` in the `DataVisualizationSkill`
  folder. It creates all four in `..\skill-test-runs\` (outside the project, so no instruction file such as a
  `CLAUDE.md` in the project folder leaks into the tests) and
  copies the skill into the `claude-*` folders.
- **On any other computer:** create the four folders yourself, copy the matching dataset into each, and copy the
  skill into `.claude\skills\dashboard-builder\` inside the two `claude-*` folders.

## 5. Run the tests

One message in plain words is enough: the skill does the full run by default (cleaning, the interactive dashboard,
the one-page website with its story, all checks and the run report), and nobody needs to know its file names. For
each folder, start a new session in it and send the plain request first, without naming the skill, to test whether
the model picks it up by itself. Only if it does not, send the same request again, calling the skill by name.

**Crime** (`claude-crime`, `bionic-crime-r2`):

- Plain request: Here is Bangladesh_Crime_Statistics_Jan2019-Sep2026.xlsx. Show the monthly trend of cases, the police
  units with the most cases, and how the mix of crime types changes by year, with filters for crime type and unit type.
- By name (only if needed): the same request, starting with `/dashboard-builder` in Claude Code or `@dashboard-builder`
  in Bionic.

**Food prices** (`claude-food`, `bionic-food-r2`):

- Plain request: Here is wfp_food_prices_bgd.csv. Show the monthly retail price of a commodity, the average price by
  division, and the 10 most expensive markets, with filters for commodity and division.
- By name (only if needed): the same request, starting with `/dashboard-builder` in Claude Code or `@dashboard-builder`
  in Bionic.

If time allows, also try a very short request in a fresh folder, such as "Make a dashboard from wfp_food_prices_bgd.csv.",
to show that a plain request with no details also gets the full run.

While it runs, watch for these and write them down:

- **Did the agent use the skill on its own** with the plain request, or only when called by name? Record this:
  it is one of the results.
- **Did every check pass** (`check_app.py`, `check_page.py`)? If something failed, did the agent fix it alone, or did you
  have to help?
- **Did it finish without help?** The agent should say it is done and explain the results in plain words, and
  `out/RUN_REPORT.md` should list no skipped steps.
- **How long did it take**, and was anything odd (a wrong chart, a slow step, a question it asked)?

After each run, check that `out/RUN_REPORT.md` exists. If it does not, send: "Write the run report with
report_run.py: use my first message as the request, and give your app name and your model name." Then open the
results: double-click `out/dashboard/run_dashboard.bat` for the dashboard, and open `out/page/index.html` for the page.

Add a short block for the run to `test-notes.md` under "Harness runs":

```
Run:          claude-food
Harness:      Claude Code <version>        Model: <name>        Date:
Skill used:   on its own / only after @dashboard-builder
Checks:       all passed / <what failed>
Help given:   <anything you had to say or fix, or "nothing">
Notes:        <anything odd>
```

## 5b. Round 2: test the fixed skill

Round 1 (Bionic with Gemma 4 12B) found six problems, and the skill now handles them (fixes 13 to 18 in
`test-notes.md`). Test again in fresh folders, so the round 1 folders stay as evidence:

1. Run `.venv\Scripts\python tools\make_test_runs.py --round 2`. It creates `claude-crime-r2`, `claude-food-r2`,
   `bionic-crime-r2` and `bionic-food-r2`.
2. In Bionic, check that the skill shows the new version: SKILL.md step 5 must mention `run_all.py`. If Bionic keeps its
   own copy of skills, remove the skill in Settings → Skills and add the `dashboard-builder` folder again.
3. Send message 1 without naming the skill first, to see whether the model picks it up by itself. If it does not, send
   it again starting with `@dashboard-builder`, and note that.
4. Record each run in `test-notes.md` as before.

## 6. Take screenshots

`tools/screenshot.py` takes a screenshot of a dashboard or a page with Microsoft Edge, and lists every network
request that leaves the computer (there should be none):

- Dashboard: `.venv\Scripts\python tools\screenshot.py dashboard <run>\out\dashboard shot.png`
- Page: `.venv\Scripts\python tools\screenshot.py page <run>\out\page\index.html shot.png`

## 7. Package

Make the zip: `.venv\Scripts\python tools\package.py` writes `dist\dashboard-builder.zip`, the skill folder without caches.

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| `unexpected keyword argument` (for example `chart_data`) when the dashboard starts | It was started by hand with another Python whose packages are older. Use `run_dashboard.bat` (or `run_dashboard.sh`) in the dashboard folder instead. |
| A script says a package is missing | Run the install command it prints. |
| The first `streamlit run` waits for an email address | Always add `--server.headless true`. |
| Port 8501 is busy | Add `--server.port 8502`. |
| Reading the Excel file fails | `python -m pip install openpyxl` |
| The agent does not use the skill | Start the message with `@dashboard-builder` (Bionic) or "Use the dashboard-builder skill." (Claude Code), and record it. |
| `build_app.py` says a column is not found | The agent must use the exact column names that `clean_data.py` prints at the end. |
| The local model stops halfway or loops | Use a larger model or a longer context, then send the next step yourself ("Now run step 5 of the skill"). |
| Screenshots fail | Install Playwright (`python -m pip install playwright`); without Edge, run `python -m playwright install chromium`. |

## 9. Compatibility already checked

On Windows, the self-test and both datasets passed every check on three sets of versions: Python 3.10 with
Streamlit 1.32, pandas 1.5 and Plotly 5.18; Python 3.13 with Streamlit 1.41, pandas 2.2 and Plotly 5.24; and
Python 3.13 with Streamlit 1.67, pandas 3.1 and Plotly 7.1. Linux and macOS have not been tested yet. To check
one, run step 2 there and note the result in `test-notes.md`.
