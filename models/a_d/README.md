# Models A-D: rebuild and backtest (2026-12-08)

Model F files were only read, never changed. Everything here is new.

## Files
- `handoff_v8_5/`: Jamis's A-D handoff (v8.5 engine, data through 2026-11-29, archived D weights). Unchanged copy.
- `abcd_engine.py`: fast re-implementation of the A-C formulas and D's 5 features. Matches the handoff's
  holdout and Dec 8 reference forecasts to 3e-15, and the dashboard's Nov 30 A-D numbers to within 0.003.
- `agg.py`: aggregates MoneyPuck game logs (2008-09..2025-26 + Dec 8 upload for 2026-27) to /tmp/agg.
- `backtest_abcd.py` -> `preds_abcd_2008_2026.csv.gz`: walk-forward A, B, C, D_wf (refit each season on prior
  seasons), D_arch (archived weights). Each game uses only team games dated before it, same season.
- `evaluate.py` -> `eval_summary.csv`, `eval_by_season.csv`, `eval_all_games.csv.gz`, `eval_output.txt`.
  Adds F_wf (F's 14 features + settings, refit each season on prior seasons; features in
  `f_features_2008_2026_dec8.csv.gz`, built with models/v8_8 factors_hist.py on Dec 8 data), F_locked (results_log_v8_8),
  market (avg no-vig across books, latest pull), HOME (prior-season home rate).

Re-run: `python agg.py && python backtest_abcd.py && python evaluate.py` (needs /tmp/nhl_hist for F features,
or use the saved csv).

## Results (Brier, lower is better)
| Window | games | A | B | C | D | F | Market |
|---|---|---|---|---|---|---|---|
| Nov 30-Dec 7 (new) | 55 | .221 (40-15) | .232 (35-20) | .236 (33-22) | D_arch .219 (36-19) | F_locked .214 (39-16) | - |
| same, games with odds | 45 | .217 | .232 | .234 | D_arch .217 | F_locked .207 | .208 |
| 2026-27 to Dec 7 | 400 | .242 | .239 | .243 | D_wf .2345 | F_wf .235 | - |
| 2009-10..2025-26 | 17,034 | .2433 | .2444 | .2448 | D_wf .2378 | F_wf .2385 | - |

Always-home baseline: .248 historical. Archived D weights historically: .2431.

## Caveats
- Reconstructed A-D for Nov 30+ use MoneyPuck data through the previous day (Dec 8 download), so they had
  fresher stats than the locked F forecasts (F's stats were frozen ~Nov 21). That favors A-D.
- Historical shootout games have no winner in MoneyPuck data, so they are not graded (still used as scoring history).
  2026-27 games are graded with official winners, shootouts included.
- Data repair: 106 Arizona home games in 2011-13 are labeled AWAY in MoneyPuck with ARI as its own opponent; fixed
  to ARI home. 2 other inconsistent games dropped.

## Component comparison and transplants (2026-12-08, components.py, components_check.py)
All variants walk-forward (refit each season on prior seasons). Experimental only; live F untouched.
Output: components_results.csv, components_preds.csv.gz, components_output.txt.
- Strongest single pieces (Brier gain vs home-only, x1000): B xG logit 8.4, F xgd_pg 8.0, A goals logit 7.4, F xg5_share 7.1,
  F gd_pg 6.6. Small but real: special teams 2.1-2.5, starter GSAx 1.4, b2b 0.6. ~0: team goalie GSAx (C), rest, games_7d, travel, tz.
- Raw A-C Poisson outputs are miscalibrated (no home-ice term): refitting each with a home intercept improves B by 5.5 and A by 2.5 (2019-25).
- Best transplant: F Lean7 + A's smoothed-goals logit. History .2369 vs F_wf .2385; 2019-25 -1.06 [-1.87,-0.24];
  2026-27 .2294 vs .2353; 45 market games .2047 vs market .2078 (noise-level).
- No help / hurts: C goalie rate into F or D (zero; can be dropped from D), B logit into F (redundant with xgd_pg),
  travel/rest into D (hurt). D + starter GSAx helps (-0.47 on 2019-25).
