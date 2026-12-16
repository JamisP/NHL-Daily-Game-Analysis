# Model F v9.0 challenger: v8.9 + lineup talent (created 2026-12-13, at Jamis's request to add news/context factors)

v8.8 and v8.9 files, logs and the daily odds pull are untouched. v9.0 only reads the v8.9 forecast log and writes its own files.

## What it adds
lineup_talent_diff = home minus away sum of player ratings over the skaters who dressed in each team's PREVIOUS game.
Player rating = MoneyPuck gameScore per game: this season + 0.5 x last season + 0.25 x two seasons ago, shrunk to 0 (replacement)
with 10 games. This is how trades, waivers, call-ups and long injuries reach the model: the lineup changes, so the sum changes.
logit(F90) = a + b*logit(F89_home) + c*lineup_talent_diff (model_f90_registry.json, frozen, fit on walk-forward predictions 2009-26).

## Test (research/, all walk-forward: refit each season on earlier seasons only)
| factor added to v8.9 design | Brier change x1000, 2009-26 (95% CI) | 2026-27 to Dec 7 |
|---|---|---|
| lineup talent, previous game lineup (no news) | -1.61 (-2.32..-0.95), 15 of 18 seasons better | -2.37 (-6.0..+1.3) |
| lineup talent, tonight's actual lineup (= perfect injury news) | -1.94 | -1.66 |
| win/loss streak, hot/cold flags, last 5/10 win%, form vs season, last-10 luck | 0 to +0.14 (no help) | ~0 |
| roster churn count | +0.08 | +0.25 |
| rest/travel/tz/games_7d re-check | +0.07 | +0.45 |
Market games: 45 (Nov 30-Dec 7) .198 vs market .208; approx backfill Dec 8-11 (28 games, ratings include later games): .212 vs market .205. Too few to call.

## Daily
python -I model_f90_daily.py <forecast_log_v8_9_DATE[_r1300].csv> <official results csv through yesterday> forecast_log_v9_0_DATE[_r1300].csv
Run after the v8.9 forecast is written. Downloads moneypuck seasonSummary skaters 2024-2026 and NHL boxscores (api-web.nhle.com).
Grade F90_home the same way as F89 (append-only results log). Promotion rule as before: ~150 locked games beating v8.9.
Grading: python -I grade_v90.py forecast_log_v9_0_<yday>.csv <official csv> -> results_log_v9_0.csv (append-only). Daily tracking from Dec 13 (Jamis approved).
