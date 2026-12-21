# NHL Daily Game Analysis

A daily NHL win-probability model, built and graded in public view of the sportsbook market.
Every morning the model locks a forecast for each game before puck drop, then grades it against the
official result and against the FanDuel / DraftKings no-vig moneyline.

## What's here

| Folder | What it holds |
|---|---|
| `models/v8_8`, `models/v8_9`, `models/v9_0` | Model F versions: daily forecast scripts, frozen coefficient registries, and append-only forecast and results logs. v8.9 is the main model; v9.0 (adds lineup talent) is a challenger. |
| `models/a_d` | Models A–D (Skellam goal model and component engines), walk-forward backtests 2008–2026 |
| `models/market_track` | Head-to-head scoring of the locked forecasts against the market. Start with `METHODOLOGY.md`. |
| `betting/v1`, `betting/v2` | Underdog screen and daily bet-plan tools (50/50 model/market blend, quarter Kelly), with graded plan logs and a post-mortem |
| `odds/v1` | The Odds API connector (FanDuel, DraftKings) and saved odds pulls used for grading |
| `site` | The dashboard: a static page (`index.html`, built from `site/beta/`) that loads `data.json` when it opens |
| `dashboard_v8_8` | The daily scripts that write the dashboard's `data.json` |
| `analysis_*` | Factor research, holdout tests, month-one review, Stanley Cup simulation |
| `NHL_Game_Intelligence_AI_Handoff.md` | Original project brief and design notes |

## How a day runs
Everything below now runs without Claude: `python refresh/run_daily.py morning`, `odds` and `goalies` (see [refresh/README.md](refresh/README.md)).

1. Pull team and goalie game logs from MoneyPuck and the official schedule/results from `api-web.nhle.com`.
2. Read projected and confirmed starting goalies.
3. Lock forecasts (UTC timestamp) in `models/*/forecast_log_*.csv`.
4. Pull odds once around midday ET.
5. After games, grade into the append-only `results_log_*.csv` and rerun `models/market_track/track.py`.

## Dashboard (Beta layout, Dec 2026)
The dashboard works like the NFL, NBA and MLB ones: a static page plus a data file.
- `site/index.html` is the page. It holds no data: when it opens it loads `site/data.json`.
- `site/beta/` holds the page sources; `python3 -I site/beta/build.py` rebuilds `site/index.html`. The page changes only when the layout does.
- `dashboard_v8_8/dash_refresh.sh` is the daily refresh. It writes `data.json` only (slate, goalies, odds, results, graded records, bet plan, market tracker), so a refresh can never change the layout. Publish just `data.json` afterwards.

Layout:
- **Today:** each game's win chance with the three things pushing the model hardest, a scorecard of forecasts locked before puck drop against the FanDuel/DraftKings no-vig line, starting-goalie scenarios (confirmed starter vs team-average goaltending), and a test of which factors really help.
- **Game page** (`#game-<id>`): a one-paragraph verdict and the top 3 reasons, the other side's case, then the detailed tabs.
- **How the model works** (`#how-<tab>`): every accuracy, method and data tab from v1.0.

The "why the model leans" split is approximate: home ice, rest and travel, and goalies are worked out from the model's own numbers, and team strength is what is left.

Daily scripts in `dashboard_v8_8/` (each reads and writes `data.json`, never the page):

| Script | What it updates |
|---|---|
| `refresh_slate.py` | slate, goalies, schedule, new official results, graded locked forecasts, warnings, odds, "team stats through" date |
| `embed_betplan.py` | bet plan, v8.9 and v9.0 forecasts |
| `add_market_track.py` | reruns `models/market_track/track.py` and copies its `summary.json` in |
| `check_data.py` | checks the file is strict JSON and has what the page needs, before publishing |
| `export_data.py` | one-time move from the old page with data built in |

Until Dec 21 2026 the data was built into one HTML page that the daily scripts edited in place (`add_*.py`, `build_dash.py`, `apply_nhl_beta.py`); those scripts are in the git history.

## Integrity rules
- Forecast and results logs are append-only; past predictions and frozen coefficients are never edited.
- Every graded forecast was locked before puck drop, and the tracker checks each graded number against its lock file.
- Games without a pre-game odds pull are left out, not filled in.

## Results so far
See `models/market_track/summary.json` (refreshed daily). Short version as of mid-December 2026: the
models pick the same winners as the market about as often, and none has yet shown a statistically
significant Brier-score edge over the no-vig line.

## Data not included
Raw source data is not redistributed here. To rebuild:
- MoneyPuck data (https://moneypuck.com/data.htm): historical game-by-game team, line, skater and goalie files.
- Daily Faceoff starting-goalie pages, read on the day.
- An Odds API key, set as the `ODDS_API_KEY` environment variable (never commit it).

The daily scripts find the repo themselves and keep working data in `data/work/` (set `NHL_REPO` / `NHL_WORK` to change). Older research scripts in `analysis_*` still use the original `/mnt/project-files` and `/tmp` paths.

## Disclaimer
Research and record-keeping only. Not betting advice.
