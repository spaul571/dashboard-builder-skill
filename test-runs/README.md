# Test runs (round 2, 20 November 2026)

Each folder is one test of the same `dashboard-builder` skill: one harness, one dataset, one new chat.
The results are summarised in [../report/TEST_REPORT.md](../report/TEST_REPORT.md).

| Folder | Harness | Model | Dataset |
|---|---|---|---|
| `claude-crime-r2` | Claude Code (VS Code extension) | Claude Opus 5.5 | Bangladesh crime statistics (Excel) |
| `claude-food-r2` | Claude Code (VS Code extension) | Claude Opus 5.5 | WFP food prices in Bangladesh (CSV) |
| `claude-temp-r2` | Claude Code (VS Code extension) | Claude Opus 5.5 | Hourly temperatures in 36 cities (CSV) |
| `bionic-crime-r2` | LM Studio Bionic | Gemma 4 12B Q4_K_M, local | Bangladesh crime statistics (Excel) |
| `bionic-food-r2` | LM Studio Bionic | Gemma 4 12B Q4_K_M, local | WFP food prices in Bangladesh (CSV) |
| `bionic-temp-r2` | LM Studio Bionic | Gemma 4 12B Q4_K_M, local | Hourly temperatures in 36 cities (CSV) |

## What is in each folder

- `CHAT.md`: the prompts and the agent's replies, copied from the harness's chat history, with every command it ran.
  The model's hidden reasoning and the tool output are left out.
- `work/`: what the agent wrote and what the scripts produced on the way: `profile.json`, `clean_plan.json`,
  `cleaning_log.json`, `clean.parquet`, `spec.json`, `narrative.json` (if the agent wrote the story) and
  `run_log.jsonl` (every script run, with its result).
- `out/RUN_REPORT.md` and `out/run_report.json`: the run report that the skill's last step writes.
- `out/dashboard/`: the Streamlit dashboard. Start it with `run_dashboard.bat` (Windows) or `sh run_dashboard.sh`,
  or run `python -m streamlit run app.py --server.headless true` in that folder.
- `out/page/index.html`: the one-page website, with the dashboard on top and the story below. It opens offline.

## Left out of this copy

- The input datasets: they are in [../datasets/](../datasets/).
- The `.claude/skills/dashboard-builder` copies in the `claude-*` folders: they are byte-identical to
  [../dashboard-builder/](../dashboard-builder/).
- `claude-temp-r2/out/page/data/data.csv` (83 MB, the cleaned data as CSV): it is too large for GitHub. The page's
  "Cleaned data (CSV)" link in that run does not work here; `build_page.py` writes the file again.
- `__pycache__` folders.

The starters (`run_dashboard.bat`, `run_dashboard.sh`) name the Python of the computer that built the dashboard.
On another computer they fall back to `python` (`python3` in the `.sh` starter), which needs the packages in
`dashboard-builder/requirements.txt`.
