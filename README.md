# dashboard-builder: a portable Agent Skill for dashboards

`dashboard-builder` is an Agent Skill in the open SKILL.md format. Give an AI agent a data file (CSV, Excel or
Parquet) and a request in plain words, and the skill makes the agent:

- profile and clean the data;
- build an interactive **Streamlit dashboard**, with KPI cards, filters, and charts that have titles, unit labels and
  computed captions;
- build a **one-page website** with the same dashboard on top and a data story below, whose numbers come from the data;
- check everything and write a run report.

The agent never writes dashboard code: it writes a short JSON spec, and the skill's templates draw the charts. The
same folder runs unchanged in any agent harness that reads SKILL.md skills. It has been tested in Claude Code and in
LM Studio Bionic with a local model.

![A dashboard made by the skill in Claude Code from the Bangladesh crime statistics](report/screenshots/claude-crime-r2-dashboard.png)

## What is in this repository

| Path | What it is |
|---|---|
| [`dashboard-builder/`](dashboard-builder/) | The skill: `SKILL.md`, `scripts/`, `templates/`, `references/`, `requirements.txt`, `README.md`. Its README explains setup and use. |
| [`dist/dashboard-builder.zip`](dist/dashboard-builder.zip) | The skill folder as a zip, ready to install. |
| [`report/TEST_REPORT.md`](report/TEST_REPORT.md) | The test report: setup, prompts, results, and screenshots of every dashboard and page. |
| [`test-runs/`](test-runs/) | Six test runs in two harnesses: chats, the agent's files, run reports, dashboards and pages. |
| [`dev-runs/`](dev-runs/) | Two runs made while building the skill, by running its scripts directly. |
| [`datasets/`](datasets/) | The test datasets and their sources. |
| [`SETUP_AND_TESTING.md`](SETUP_AND_TESTING.md) | How to set the skill up on a new computer and repeat the tests. |
| [`test-notes.md`](test-notes.md) | Development notes: every failure found, how it was fixed, and each harness run. |
| [`tools/`](tools/) | Helper scripts that are not part of the skill: test folders, screenshots, the zip. |

## Quick start

1. Install Python 3.10 or newer, then the packages:
   `python -m pip install -r dashboard-builder/requirements.txt`
2. Check that the skill works on your computer: `python dashboard-builder/scripts/selftest.py`.
   It prints PASS five times.
3. Put the skill into your agent:
   - **Claude Code:** copy `dashboard-builder` into `.claude/skills/` in your project.
   - **LM Studio Bionic:** add the folder in Settings → Skills.
4. Ask in plain words, for example: "Here is sales.csv. Build a dashboard of monthly sales by region, with a filter for
   product." To call the skill by name, start the message with `/dashboard-builder` in Claude Code or
   `@dashboard-builder` in Bionic.

Details for each harness are in [dashboard-builder/README.md](dashboard-builder/README.md) and
[SETUP_AND_TESTING.md](SETUP_AND_TESTING.md).

## Test results

Six tests were run on 20 November 2026: two harnesses, each with the three datasets.

| Run | Harness · model | Skill picked up | Result | Help given |
|---|---|---|---|---|
| claude-crime-r2 | Claude Code · Claude Opus 5.5 | named | all checks passed; story written | none |
| claude-food-r2 | Claude Code · Claude Opus 5.5 | named | all checks passed; story written | none |
| claude-temp-r2 | Claude Code · Claude Opus 5.5 | on its own | all checks passed; story written | none |
| bionic-crime-r2 | LM Studio Bionic · Gemma 4 12B (local) | named | all checks passed; one mixed-average warning left; automatic story | answered two questions |
| bionic-food-r2 | LM Studio Bionic · Gemma 4 12B (local) | named | all checks passed; three mixed-average warnings left; story written | none |
| bionic-temp-r2 | LM Studio Bionic · Gemma 4 12B (local) | on its own | all checks passed after a failed build was pointed out; automatic story | said the files were missing |

An earlier round with Gemma found six problems in the skill, and all six were fixed before round 2. Round 2 found six
more, which are listed with their next steps in the [test report](report/TEST_REPORT.md#findings).

## Test datasets

The skill works with any CSV, Excel or Parquet file. These three public datasets are its test data:

- **Bangladesh crime statistics, January 2019 to September 2026:** Bangladesh Police Headquarters, merged from the
  monthly PDFs in [bangladesh-crime-viz](https://github.com/spaul571/bangladesh-crime-viz).
- **Bangladesh food prices, 1998 to 2026:** World Food Programme on the Humanitarian Data Exchange (HDX), licence CC BY-IGO.
- **Hourly temperatures in 36 cities, 2012 to 2017:** "Historical Hourly Weather Data 2012-2017" on Kaggle, from
  OpenWeatherMap, licence ODbL.

Sources and checksums are in [datasets/README.md](datasets/README.md).
