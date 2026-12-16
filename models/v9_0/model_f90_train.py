"""v9.0 = v8.9 output + lineup talent adjustment (stacked, frozen).
logit(P90) = a + b*logit(F89_home) + c*lineup_talent_diff
lineup_talent_diff = home minus away sum of pre-game player ratings (MoneyPuck gameScore per game, this season + 0.5 last + 0.25 two ago,
shrunk to 0 with 10 games) over the skaters who dressed in each team's PREVIOUS game (no injury news needed).
Fit on walk-forward v8.9-design predictions 2009-10..2026-27 through Dec 7 (research/test_ctx.py preds)."""
import json, sys, datetime as dt, pandas as pd, numpy as np
from sklearn.linear_model import LogisticRegression
p=pd.read_csv(sys.argv[1]); R=pd.read_csv(sys.argv[2])[['gameId','gs_abs_lag_rd']]
d=p.merge(R,on='gameId').dropna(subset=['base','gs_abs_lag_rd']); d=d[d.season>=2009]
d['lb']=np.log(d.base/(1-d.base)); m=LogisticRegression(C=1e6,max_iter=2000).fit(d[['lb','gs_abs_lag_rd']],d.y)
q=m.predict_proba(d[['lb','gs_abs_lag_rd']])[:,1]
J=dict(model='F v9.0 (v8.9 + lineup talent)',created_utc=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
 intercept=float(m.intercept_[0]),coef_logit_f89=float(m.coef_[0][0]),coef_lineup=float(m.coef_[0][1]),n_train=int(len(d)),
 lineup_rating=dict(metric='MoneyPuck gameScore per game, situation all',weights=[1,0.5,0.25],shrink_games=10,replacement=0.0),
 same_sample_brier=float(((q-d.y)**2).mean()),base_same_sample_brier=float(((d.base-d.y)**2).mean()),
 walk_forward='research/context_factor_results.csv: hist 2009-26 .2353 vs v8.9 design .2369 (diff -1.61e-3, 95% CI -2.32..-0.95, 15 of 18 seasons better); 2026-27 to Dec 7 .2271 vs .2294 (CI -6.0..+1.3)')
json.dump(J,open(sys.argv[3],'w'),indent=1); print(J)
