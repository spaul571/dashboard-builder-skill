# dashboard-builder

An Agent Skill in the open SKILL.md format. Given a data file and a plain-language request, an AI agent
uses it to build a working, interactive Python dashboard (Streamlit), and on request a one-page website
with the dashboard on top and a data story below. The same folder works unchanged in any harness that reads SKILL.md
skills, including Claude Code, LM Studio Bionic, OpenCode and Codex.

Example request:

> Here is loans.csv. Build a dashboard showing monthly disbursement trend, NPL % by branch, and the
> top 10 borrowers, with a filter for product type.

## What it does

1. **Clarify** the request: charts, KPIs, filters, and the kind of output.
2. **Profile** the data: columns, types, missing values, sample rows, and hints about problems.
3. **Clean** it: safe fixes always (trimmed text, numbers and dates stored as text, Bangla digits, label
   spellings, duplicates); more on request (total rows, units, missing values, wide to long). Every step is logged.
4. **Choose charts** by writing a small JSON spec. The agent never writes dashboard code.
5. **Generate** one or more outputs from tested templates.
6. **Verify** with check scripts: the app runs headless, every filter works, the server starts, nothing
   loads from the web, every number in a story comes from the data, and the input file is unchanged.
7. **Report back** with the cleaning summary, what each chart shows, and how to open the result.

## Outputs

| Output | Script | What you get |
|---|---|---|
| `dashboard` (default) | `build_app.py` | Streamlit app: filters in the sidebar, KPI cards, charts in a one-screen grid with a computed caption under each, and a "Data and cleaning" tab |
| `page` | `build_page.py` | One HTML file, like a data-story website: on top the dashboard, which fits the window on any screen (KPI cards, the same charts and captions, a drop-down for the main filter with each value computed in advance); below it the story, with a headline, a standfirst, one section per chart with text whose numbers are filled in from the data, and the data notes. Opens without a server and prints cleanly to PDF |

Both use the same spec and the same chart code, so they always agree. Every run ends with
`report_run.py`, which writes `out/RUN_REPORT.md`: the request, the data, the cleaning, what was built, the
checks, and what failed and was fixed on the way (every script records itself in `work/run_log.jsonl`).

## Files

```
dashboard-builder/
  SKILL.md                 instructions for the agent
  README.md                this file
  requirements.txt         Python packages
  scripts/
    profile_data.py        profile a CSV, Excel or Parquet file
    clean_data.py          safe fixes + optional cleaning plan; writes clean.parquet and cleaning_log.json
    build_app.py           check the spec against the data and write the Streamlit app
    check_app.py           run the app headless, change every filter, start the server, check the input file
    build_page.py          write the one-page website (dashboard, then story)
    check_page.py          check the one-page website
    report_run.py          write the run report (out/RUN_REPORT.md)
    run_all.py             build, check and report in one command (steps 5 to 7)
    selftest.py            run every step on a small messy sample
    common.py              shared helpers
  templates/
    app.py                 the Streamlit dashboard
    charts.py              chart builders and grid layout (shared by all outputs)
    facts.py               computed facts, captions and KPI values
    theme.py               colours and chart layout
    page.html              the one-page website
    config.toml            Streamlit settings: no telemetry, headless, local only
    spec_example.json      the example request above, as a spec
    narrative_example.json an example story text with placeholders
  references/
    cleaning.md            cleaning plan steps
    story.md               how to write the story text
```

## Setup

You need Python 3.10 or newer, on Windows, macOS or Linux. On Windows, install it from python.org and tick
"Add python.exe to PATH". Do these steps in order, in the folder that holds `dashboard-builder/`:

1. Create a virtual environment, so the packages do not mix with other Python installs:
   - Windows (PowerShell): `py -m venv .venv`, then `.venv\Scripts\activate`
   - macOS or Linux: `python3 -m venv .venv`, then `source .venv/bin/activate`
2. Install the packages: `python -m pip install -r dashboard-builder/requirements.txt`
3. Check the install: `python dashboard-builder/scripts/selftest.py`. It runs every step on a small, messy
   sample (and checks that a misspelled file name and a broken story text are caught). It must print PASS five
   times, then "The skill works on this computer."
You do not need to tell an agent which Python to use. If its Python lacks a package, the scripts print the exact
install command for it, and every dashboard gets a double-click starter (`run_dashboard.bat`, `run_dashboard.sh`)
that uses the Python that built it.

## Add it to a harness

The folder content is the same everywhere; only the place you put it changes. Do not edit the files between harnesses.

- **Claude Code:** copy the folder to `.claude/skills/dashboard-builder/` inside the project folder you will work in
  (or to `~/.claude/skills/dashboard-builder/` for all projects). Start Claude Code in that project folder; it uses
  the skill when a request matches the skill's description.
- **LM Studio Bionic:** load a local model that can call tools (for example gpt-oss-20b). In Settings → Skills, add
  the `dashboard-builder` folder. Allow Bionic to run commands, and set your project folder as its working folder.
  If the model does not pick up the skill on its own, start the message with `@dashboard-builder`.
- **OpenCode:** `.opencode/skills/dashboard-builder/` in the project (it also reads `.claude/skills/` and `.agents/skills/`).
- **Codex CLI:** `.agents/skills/dashboard-builder/` in the project (older versions: `~/.codex/skills/`).

For a clean test, use a project folder that has no `CLAUDE.md` or `AGENTS.md` above it, because harnesses also read
those files from parent folders and would give the agent extra instructions.

## What to ask

No technical words are needed. Put the data file in the folder the agent works in, then just say what you want to
see. Any such request starts the full run: cleaning, the interactive dashboard, the one-page website with its story,
all checks, and the run report. The agent picks the charts itself when you name none, and it answers in plain words.

Examples:

- "Make a dashboard from sales.csv."
- "Show me what is in my spreadsheet."
- "Here is sales.csv. Show the monthly revenue trend, revenue by region and the 10 best-selling products, with
  filters for region and product category."
- "Tell the story of this crime data in charts."

To call the skill by name, start the message with its name in your app's style, then say what you want:

| App | Call it by name |
|---|---|
| Claude Code | `/dashboard-builder` followed by your request, or "use the dashboard builder" |
| LM Studio Bionic | `@dashboard-builder` followed by your request |
| Codex CLI | `$dashboard-builder` followed by your request |
| OpenCode | "use the dashboard-builder skill" in your request |

Calling it by name helps small local models, which sometimes miss that a skill fits. Add "only the dashboard" or
"only the story page" if you want just one of them. When it is done, double-click `run_dashboard.bat` in the
`out/dashboard` folder (on macOS or Linux, run `sh out/dashboard/run_dashboard.sh`), and open `out/page/index.html`.

## Test it

1. Put a data file in the project folder (for example `loans.csv`) and start a new session there.
2. Send a request (see "What to ask").
3. The agent profiles and cleans the data, writes `work/spec.json`, then runs `run_all.py`, which builds the dashboard,
   runs every check and writes the run report. Its output must end with `ALL STEPS PASSED`.
4. The agent also builds the one-page website: it runs `run_all.py` with `--page`, writes `work/narrative.json`
   for the story, and runs it again with `--narrative`.
5. Read `out/RUN_REPORT.md`. Its "Steps skipped" and "Warnings" sections show anything the agent left out, for
   example a check it did not run, a story text it wrote but did not use, or an average that mixes different things.
6. Open the results: double-click `out/dashboard/run_dashboard.bat` (Windows) or run `sh out/dashboard/run_dashboard.sh`
   (macOS, Linux); the dashboard opens in your browser. Open `out/page/index.html` for the page.

A run leaves these files in the project folder. The original data file is never changed.

```
work/   profile.json, clean.parquet, cleaning_log.json, spec.json, narrative.json, run_log.jsonl
out/    dashboard/ (the Streamlit app), page/ (index.html and its data), RUN_REPORT.md, run_report.json
```

## Use it without an agent

```
python dashboard-builder/scripts/profile_data.py data.csv
python dashboard-builder/scripts/clean_data.py data.csv --out work/clean.parquet
python dashboard-builder/scripts/build_app.py --data work/clean.parquet --spec work/spec.json --out out/dashboard
python dashboard-builder/scripts/check_app.py out/dashboard
python dashboard-builder/scripts/build_page.py --data work/clean.parquet --spec work/spec.json --out out/page
python dashboard-builder/scripts/check_page.py out/page
python dashboard-builder/scripts/report_run.py --request "what the user asked"
# or steps 5 to 7 in one go:
python dashboard-builder/scripts/run_all.py --data work/clean.parquet --spec work/spec.json --page --request "what the user asked"
python -m streamlit run out/dashboard/app.py --server.headless true
```

Copy `templates/spec_example.json` to `work/spec.json` and edit it for your data before the build steps.

## Compatibility

Python 3.10 or newer, on Windows, macOS or Linux. Tested on Windows with three sets of versions; the
self-test and both test datasets pass all checks on each:

| Set | Python | Streamlit | pandas | Plotly | pyarrow |
|---|---|---|---|---|---|
| old | 3.10 | 1.32 | 1.5 | 5.18 | 14 |
| mid | 3.13 | 1.41 | 2.2 | 5.24 | 18 |
| new | 3.13 | 1.67 | 3.1 | 7.1 | 26 |

How the code stays compatible:
- Streamlit options that only newer versions have (card borders, KPI trend lines, chart width) are used only
  when the installed version has them.
- No `tomllib`, so the scripts run on Python 3.10; date parsing falls back cleanly on pandas 1.x.
- Each dashboard has a starter (`run_dashboard.bat`, `run_dashboard.sh`) that uses the Python that built it,
  because another Python on the same computer may have older or missing packages.

macOS and Linux have not been tested yet; the code uses no Windows-only calls.

## Safety

- The input file is only read. Every output goes to new files, and the checks compare the input's
  SHA-256 hash before and after.
- Data is treated as untrusted: no `eval`, no code from the data or the spec, no HTML from the data;
  text from the data is escaped in the dashboard and set as plain text in the HTML pages.
- No network calls: Streamlit telemetry is off, the server listens on 127.0.0.1 only, Plotly is
  served locally, and there are no map tiles, web fonts or CDN links.

## Troubleshooting

- **`unexpected keyword argument` or other errors when starting the app:** it was started with a Python whose
  packages are older or different. Start it with `run_dashboard.bat` or `run_dashboard.sh` instead.
- **A script says a package is missing:** run the install command it prints.
- **The first `streamlit run` waits for an email address:** always pass `--server.headless true`.
- **Port 8501 is busy:** add `--server.port 8502`.
- **Reading Excel fails:** `python -m pip install openpyxl` (for `.xls`: `xlrd`).
- **`build_app.py` reports an unknown column:** use the exact names that `clean_data.py` prints at the end.
- **The agent does not use the skill:** start the message with `@dashboard-builder` (Bionic) or
  "Use the dashboard-builder skill." (Claude Code).
