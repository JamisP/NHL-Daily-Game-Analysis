# Model F v8.9: Lean 7 + Model A smoothed goal rate (created 2026-12-08, at Jamis's request)

v8.8 Model F files and logs are unchanged; v8.8 keeps being graded alongside.
- Features (home minus away): xgd_pg, gd_pg, xg5_share, xg5_share_l5, b2b, special_teams_net, starter_gsax60, plus A_goals_logit
  (logit of Model A's Skellam home-win chance from shrunk season goals for/against, prior 3, k=5; shootout winners' extra goal removed).
- One frozen L2 logistic (C=0.1, standardized) fit on 17,434 games 2009-10..2026-27 through Dec 7: model_f89_registry.json (model_f89_train.py).
- Walk-forward test (models/a_d/components_output.txt): Brier .2369 vs v8.8 design .2385 on 2009-26; .2294 vs .2353 in 2026-27.
- Daily: model_f89_daily.py <cities_src> <official_csv> model_f89_registry.json <slate.json> forecast_log_v8_9_<date>.csv <date>
  (needs /tmp/nhl_hist from models/v8_8/factors_hist.py and /tmp/agg from models/a_d/agg.py). F89_home uses projected starters; F89_no_starter_home sets the starter term to neutral.
- Graded forecast: F89_home in forecast_log_v8_9_<date>.csv -> results_log_v8_9.csv (append-only).
- puckline_map.json (puckline_map.py): P(win by 2+) for home/away as a logistic in logit(F89), fit on 2015-26.
- Betting plan: /mnt/project-files/betting/v2/plan.py (50/50 blend with market, 3% edge, -200..+200, quarter Kelly, $15/bet, $50/day).

## Dec 9: stats straight from moneypuck.com (no upload needed)
moneypuck.com is now reachable from the session. Daily refresh:
1. curl https://moneypuck.com/moneypuck/playerData/careers/gameByGame/all_teams.csv (team game logs, all seasons)
2. curl .../seasonSummary/2026/regular/goalies.csv for this season's goalie ids, then each
   .../careers/gameByGame/regular/goalies/<playerId>.csv
3. python -I mp_direct.py all_teams.csv <goalie_dir>   (replaces 2026-27 rows in /tmp/nhl_hist and /tmp/agg)
4. factors_hist.py <cities_src> <official_csv>, where cities_src = /tmp/nhl_export/04_engine/v0_2/context_features.py
   (unzip NHL_Game_Intelligence_Complete_AI_Export.zip to /tmp/nhl_export if missing).
Checked against Jamis's Dec 8 upload for games through Dec 7: goals/faceoffs/icetime match; xG differs by ~0.003/game on average
(MoneyPuck revisions). Copies of the 2026-27 rows used are saved in moneypuck_2026-27/<date>_direct/.

## Dec 10: goalie reads
WebFetch served a stale Daily Faceoff copy from Dec 9 (it listed six different starters), so I read the goalies with a direct curl of https://www.dailyfaceoff.com/starting-goalies/<date> and parsed __NEXT_DATA__ (pageProps.data: awayGoalieName/homeGoalieName, *NewsStrengthName; null means Unconfirmed). The raw page is saved as models/v8_8/dailyfaceoff_<date>_read<HHMM>Z.html.
- Dec 11: models/v8_9/daily_steps.py (results | grade | slate) bundles the daily results file, append-only grading and the slate/goalie build. See its docstring.

- Dec 13: add_cleanup.py (one-time patch, already applied) hides retired models and adds v8.9/v9.0 pick pills to game cards. embed_betplan.py now also embeds d.f90 from models/v9_0 when the forecast file exists.
- Dec 13: models/market_track/ (track.py, METHODOLOGY.md) scores locked forecasts against the FD/DK no-vig line. add_records.py now runs track.py and dashboard_v8_8/add_mtrack.py at its end, so the daily routine updates it with no extra step.
- Dec 14: models/v8_9/morning_run.sh <yday> <today> <prev official date> does stats, finals, grading, slate and locks in one go (writes /tmp/db_ops_<today>.json for db_write). dashboard_v8_8/dash_refresh.sh rebuilds the page.
- Dec 16: Jamis uploaded MoneyPuck files through Dec 15 (moneypuck_2026-27/2026-12-16/). They match the direct download game-for-game (xG differs by 0.002/game on average). /tmp/nhl_raw now holds them, so the goalie name list covers newer goalies. Dec 16 plan rule: puck lines need a 6%+ edge (moneylines still 3%), per Jamis. plan.py --no-log is now a dry run that writes to /tmp only.
- Dec 16: Jamis chose (after the month-one review, analysis_2026-12-16_review/) that bet plans use the goalie term only when both starters are Confirmed. betting/v2/plan.py now defaults to --goalie-rule confirmed (F89_no_starter_home otherwise); pass the _r1300 forecast when it exists so 1 PM confirmations count. --goalie-rule always = old behaviour. The graded v8.9 forecast (F89_home) is unchanged. market_track tracks the rule as its own row.
- Dec 21: the dashboard is now a static page (site/index.html) that loads data.json. dashboard_v8_8/dash_refresh.sh writes only data.json (refresh_slate.py, embed_betplan.py, add_market_track.py, check_data.py); publish only data.json. The HTML-patching scripts (add_records.py, add_mtrack.py, add_betplan.py, add_cleanup.py, apply_nhl_beta.py) are retired.
