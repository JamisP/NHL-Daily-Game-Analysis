# NHL Game Intelligence v8.5: A–D engine handoff

## Start here
This is an extraction of the actual `build.py` from `NHL_Game_Intelligence_v8_5.zip`, not a new model. `build.py` is preserved byte-for-byte. `engines_abcd.py` extracts the original shared training and feature code, exposes a callable API, and omits the player/dashboard generation loop. `legacy_v84/start.py` is the original v8.4 live updater source for historical reference; it is not a standalone runnable dashboard here (its original dashboard is not bundled).

Install the tested versions with `python -m pip install -r requirements-tested.txt`, then run `python engines_abcd.py` from this directory. It refits the archived Model D, writes weights and verification JSON, and checks the archived December 8 forecast values. For the original offline dashboard build run `python build.py`; that uses the original November 30 schedule file, not today's live schedule. All probabilities A, B, C, D and scenario refer to HOME wins; away wins are 1-p. Outputs are research snapshots, not official forecast locks.

API example:
```python
from engines_abcd import fit_engines, predict
features, model, metrics, train, test, cutoff = fit_engines()
f = predict(features, model, 'EDM', 'MIN', '2026-12-08')
print({k: f[k] for k in 'ABCD'})
```
For starter scenarios pass `starters` as a pair of (name, status, timestamp) triples, away first. Only exact `Confirmed` status and matching archived team/player name cause a substitution. IMPORTANT: the original source stores the supplied timestamp but does NOT validate its presence or enforce that it predates forecast/start time. Validate goalie announcements, schedule, started flag, and snapshot/lock timestamps upstream. Never relabel an old snapshot as a pregame lock.

## Exact models
Define S(x; m,k) = (sum(x)+k*m)/(len(x)+k), default m=3,k=5. The common win probability function uses Skellam with home and away independent Poisson means: P(H>A)+0.5*P(H=A). No separate OT/SO model.

A: Original goals baseline. From `history.csv`, use all dates strictly before target day. For each team smooth actual GF and GA using S. Away mean=(away GF+home GA)/2; home mean=(home GF+away GA)/2. Remove shootout deciding goals from scoring inputs upstream. Unknown winners still contribute scoring history when score inputs exist; no invented winner labels. Model A has no separately estimated home-ice coefficient.

B: Expected goals. Sum all-situation skater I_F_xGoals by team/game; opposing team sum provides xGA. For each rate use 0.7*S(full season)+0.3*S(last ten team games), each with same 3-goal five-game prior. Average offensive rate and opponent defensive rate as in A. Team season CSV is for xG reconciliation, not direct feature input. This is reconstructed skater xG, not a direct team-game xG feed.

C: Team goalie adjustment. For an all-situation goalie or aggregated team goalie history q, G(q)=0.7*sum(GSAx)/(sum(ice seconds)/3600+8)+0.3*sum(last five GSAx)/(sum(last five ice seconds)/3600+5); GSAx=xGoals-goals. Subtract opposing G from B's respective goal means, floor each at 0.25. Use common win function. Team rates use last five team games; individual rates use last five appearances in matching team/name history. Separate scenario substitutes confirmed starter rates where present, keeping opposing team rate if unavailable. Scenario is not Model C itself and is not historically validated.

D: StandardScaler then LogisticRegression(C=0.25,max_iter=1000), default lbfgs solver, L2 regularization. The five raw inputs in exact order are logit(A), logit(B), home GSAx rate minus away GSAx rate, away back-to-back flag minus home flag, and home special teams xG differential minus away differential. Each team's special teams differential = S(PP xG;0.5,5)-S(opponent PP xG;0.5,5). Back-to-back is 1 only when latest archived team game is one calendar day before target date. Logits clip probabilities to [1e-6,1-1e-6]. Standardize each feature using saved mean and scale, then home win = sigmoid(intercept+sum(coef_i*z_i)). `model_D_weights.json` includes full precision weights and scaler parameters. The original build refits D on every execution, using first ~70% of unique eligible dates as training, not a random split or a fixed number of games. Saved weights reproduce the archived fit only; refresh policy should be deliberate.

## Inputs and validation
`data/skater_games.csv.gz` and `data/goalie_games.csv.gz` are original reduced MoneyPuck columns; credit MoneyPuck.com (https://moneypuck.com/data.htm). `data/history.csv` contains 429 game records through 2026-11-29, 30 unknown winners; 80 otherwise known games are omitted for warmup (fewer than five prior team games). `data/audit.csv` contains original audit and result-only rows. `data/schedule.json` is the original Nov 30 schedule snapshot. `reference_dec8/` contains actual Dec 8 exports for reproducibility, including the saved schedule object in dashboard_data.json. No external verification of these historical sources was performed for this handoff. All original data are unchanged; no live network refresh.

Train=207 games before 2026-11-13; holdout=112 games from that date. Only earlier calendar dates feed team features. `backtest_holdout.csv` and `verification.json` show reproduced scores. Compare the Dec 8 forecasts (10 games x 4 models): absolute errors <= 5.56e-17. This is reproduction, not new out-of-sample evidence. For full exact behavior consult build.py. No direct injury, travel, line, official TOI or odds inputs; rest and roster features can become stale. The source does not enforce live data freshness, official game IDs or forecast locking in v8.5. Model B is the historical test leader, not a promoted production model.

## Refresh requirements
Supply refreshed reduced skater/goalie logs in the same schemas, team season file, verified game-level history including actual winners and shootout-adjusted goal totals, verified schedule and starters, audit as needed. Use source snapshots available before target day. Validate schema, duplicates, missing games and dates; reconcile schedule status before forecasting. Preserve historical locked forecasts separately, never overwrite them with new estimates. The supplied archive ends November 29 even though reference forecasts are dated December 8.
