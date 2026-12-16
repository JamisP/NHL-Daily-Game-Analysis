# v8.8 challenger: Model F (created 2026-11-30)

Status: challenger only. Not promoted. Models A-D and all earlier forecasts are untouched.

- Method: L2-regularized logistic regression (C=0.1, standardized) on home-minus-away pre-game factors:
  5v5 xG share (season, last 5), all-situations xG and goal differential per game, PP xG, PK xGA, special-teams net,
  faceoff share, team GSAx, rest days, back-to-back, games in last 7 days, travel km, time-zone change.
  F_starter adds the named starting goalie's career-to-date GSAx/60 (600-minute shrinkage).
- F_team is the primary number (no starter assumption). F_starter is a scenario using the 13:58 ET goalie snapshot,
  which conflicts with a later Daily Faceoff read for CAR and PHI, so treat it as unverified.
- Training: 18,078 regular-season games, 2008-09 to 2026-27 (through 2026-11-24). Labels from summed skater goals,
  shootout ties excluded; 2026-27 labels from official NHL results.
- Files: model_f_registry.json (features, means, scales, coefficients, intercept, data hashes, limits, same-sample test),
  forecast_log_v8_8.csv (locked prospective forecasts, append-only: never edit rows; add results in a separate file),
  tonight_features_2026-11-30.csv (inputs used), model_f.py / factors_hist.py / aggregate.py (reproduce).
- Promotion rule (proposed): only after at least ~150 locked prospective games where F beats the current default on Brier.

## 2026-12-08: fresh MoneyPuck stats
- Jamis uploaded MoneyPuck files through Dec 7 (saved in /mnt/project-files/moneypuck_2026-27/2026-12-08/). Rebuilt /tmp/nhl_hist with aggregate.py + factors_hist.py; coefficients unchanged.
- Dec 8 re-run at Jamis's request: forecast_log_v8_8_2026-12-08_stats1207.csv is the graded Dec 8 forecast (locked before puck drop). The 9 AM file forecast_log_v8_8_2026-12-08.csv (stats through ~Nov 21) is kept unchanged for reference.
- Dec 9: stats now pulled directly from moneypuck.com; see ../v8_9/README.md (mp_direct.py). Coefficients unchanged.
