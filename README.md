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
| `dashboard_v8_8` | Self-contained HTML dashboard and the scripts that rebuild it daily |
| `analysis_*` | Factor research, holdout tests, month-one review, Stanley Cup simulation |
| `NHL_Game_Intelligence_AI_Handoff.md` | Original project brief and design notes |

## How a day runs
1. Pull team and goalie game logs from MoneyPuck and the official schedule/results from `api-web.nhle.com`.
2. Read projected and confirmed starting goalies.
3. Lock forecasts (UTC timestamp) in `models/*/forecast_log_*.csv`.
4. Pull odds once around midday ET.
5. After games, grade into the append-only `results_log_*.csv` and rerun `models/market_track/track.py`.

## Dashboard (Beta layout, Dec 2026)
The published dashboard uses the Beta layout:
- **Today:** each game's win chance with the three things pushing the model hardest, a scorecard of forecasts locked before puck drop against the FanDuel/DraftKings no-vig line, starting-goalie scenarios (confirmed starter vs team-average goaltending), and a test of which factors really help.
- **Game page** (`#game-<id>`): a one-paragraph verdict and the top 3 reasons, the other side's case, then the detailed tabs.
- **How the model works** (`#how-<tab>`): every accuracy, method and data tab from v1.0.

The daily scripts keep editing the old-layout page. `dashboard_v8_8/apply_nhl_beta.py` then re-arranges a copy into the Beta layout without changing any data block (`dash_refresh.sh` does this and writes `index_beta.html`). The Beta CSS and script live in `dashboard_v8_8/beta/`; run `beta/make_apply.py` after editing them. The "why the model leans" split is approximate: home ice, rest and travel, and goalies are worked out from the model's own numbers, and team strength is what is left.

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

Scripts use absolute paths from the original working environment (`/mnt/project-files`, `/tmp/...`);
adjust them to your checkout.

## Disclaimer
Research and record-keeping only. Not betting advice.
