# Standalone daily refresh

Runs the NHL daily routine with plain Python on any computer (Windows, Mac, Linux) or in GitHub Actions. It replaces the three Claude scheduled tasks ("NHL 9 AM refresh", "NHL 1 PM goalie refresh", "Daily NHL odds pull").

```
pip install pandas numpy scikit-learn scipy
python refresh/run_daily.py morning    # about 9 AM ET
python refresh/run_daily.py odds       # about 12:15 PM ET; needs ODDS_API_KEY set in the environment
python refresh/run_daily.py goalies    # about 1 PM ET
python refresh/run_daily.py stats      # only rebuild the MoneyPuck tables
# any step: --date YYYY-MM-DD
```

**morning**
1. Pulls last night's scores from `api-web.nhle.com` and checks each against the home team's season feed. Writes a new dated `analysis_2026-11-30/nhl_official_results_..._through_<yesterday>.csv` and never edits an older one.
2. Grades yesterday's locked v8.8, v8.9 and v9.0 forecasts and the betting plan (append-only logs; games already graded are skipped).
3. Downloads MoneyPuck team and goalie game logs (`refresh/moneypuck.py`) and rebuilds the stats tables in `data/work/`.
4. Reads projected starting goalies from Daily Faceoff, builds `slate_<date>.json`, and locks today's forecasts. An existing forecast file is never overwritten.
5. Builds the betting plan if today's odds are already saved, then refreshes `site/data.json` (same steps as `dashboard_v8_8/dash_refresh.sh`, including `check_data.py`; if the check fails, `site/data.json` is left as it was).

**odds** runs `odds/v1/odds_nhl.py` (moneyline, puck line and props for FanDuel/DraftKings and others, capped at 40 credits), saves the pull in `odds/v1/output/` and builds the betting plan. The key is read only from `ODDS_API_KEY` and never written anywhere.

**goalies** re-reads Daily Faceoff and writes `_r1300` revision forecasts next to the 9 AM lock (the 9 AM lock stays the graded one), then refreshes `site/data.json`.

Working data (about 150 MB of MoneyPuck files) goes in `data/work/` (git-ignored); set `NHL_WORK` to move it. All scripts now find the repo themselves instead of using `/mnt/project-files` and `/tmp`; set `NHL_REPO` to point them at another checkout.

## Differences from the Claude runs
- Stats come straight from moneypuck.com for every season instead of the uploaded "Hockey Data" zips. `mp_direct.py` compared the two in December: goals and faceoffs identical except rare 1-unit differences, expected goals within 0.003 per game.
- `models/common/context_cities.py` replaces the never-committed v0.2 `context_features.py`. Its arena coordinates were solved from the travel distances the original produced and match them within 0.1 km.
- Results are no longer written to the artifact database; `site/data.json` carries them.

## One-time setup
The repo's logs stop on Dec 16, 2026; the live copies are in Claude's NHL project storage. Copy these into the repo once before switching over: `models/v8_8`, `models/v8_9` and `models/v9_0` forecast and results logs and slates, `analysis_2026-11-30/nhl_official_results_*`, `betting/v2/plan_*.json`, `plan_log.csv` and `plan_graded.csv`, `odds/v1/output/`, `models/market_track/`, and `dashboard_v8_8/data.json`.

## Running it on GitHub Actions
`.github/workflows/refresh.yml` runs the refresh on GitHub's servers on a schedule (Eastern time), commits the new data files and forecasts back to `main`, and then `pages.yml` republishes the dashboard.

Setup, once (Settings tab of this repo):
1. **Actions > General > Workflow permissions:** choose "Read and write permissions" so the workflow can commit results.
2. **Pages:** set Source to "GitHub Actions". Then under **Secrets and variables > Actions > Variables**, add `PAGES_ENABLED` = `true`. The dashboard is then live at `https://jamisp.github.io/<repo name>/` and updates after every run.
3. Copy in the one-time setup files listed above, then test with **Actions > (this workflow) > Run workflow**.
4. When the test run looks right, add the variable `REFRESH_ENABLED` = `true` to turn the schedule on, and turn off the matching Claude scheduled task so the two don't both run.

Delete `REFRESH_ENABLED` (or set it to anything else) to pause the schedule. GitHub can start scheduled runs a few minutes late at busy times.
For the odds step, add your The Odds API key as a **secret** named `ODDS_API_KEY` (Secrets and variables > Actions > Secrets). The workflow checks that the key never lands in a committed file.
