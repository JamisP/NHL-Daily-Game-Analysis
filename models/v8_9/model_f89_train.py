"""Model F v8.9 = 'Lean 7 + A's smoothed goal rate' (tested in models/a_d/components.py).
Fits ONE frozen L2 logistic regression (C=0.1, standardized) on every graded game 2009-10 .. 2026-27 through 2026-12-07,
using the walk-forward feature files from models/a_d (pregame-only features). Writes model_f89_registry.json."""
import json, hashlib, pathlib, datetime as dt
import pandas as pd, numpy as np
from sklearn.linear_model import LogisticRegression
AD=pathlib.Path('/mnt/project-files/models/a_d'); OUT=pathlib.Path(__file__).parent
b=pd.read_csv(AD/'preds_abcd_2008_2026.csv.gz',parse_dates=['date'])
G=pd.read_csv(AD/'f_features_2008_2026_dec8.csv.gz').drop(columns=['date','season'])
d=b.merge(G.drop(columns=['y']),on='gameId',how='inner').rename(columns={'x1':'A_goals_logit'})
FEATS=['xgd_pg_d','gd_pg_d','xg5_share_d','xg5_share_l5_d','b2b_d','special_teams_net_d','starter_gsax60_d','A_goals_logit']
tr=d[(d.season>=2009)].dropna(subset=FEATS)
mu,sd=tr[FEATS].mean(),tr[FEATS].std()
m=LogisticRegression(C=0.1,max_iter=2000).fit((tr[FEATS]-mu)/sd,tr.y)
p=m.predict_proba((tr[FEATS]-mu)/sd)[:,1]
h=lambda f:hashlib.sha256(open(f,'rb').read()).hexdigest()[:16]
R=dict(model='F v8.9 (Lean 7 + A smoothed goal rate)',created_utc=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
 features=FEATS,mean=mu.round(8).tolist(),scale=sd.round(8).tolist(),coef=m.coef_[0].round(8).tolist(),intercept=float(round(m.intercept_[0],8)),
 n_train=int(len(tr)),train_window='2009-10 .. 2026-27 through 2026-12-07',C=0.1,
 same_sample_brier=float(((p-tr.y)**2).mean()),
 walk_forward_test='models/a_d/components_output.txt: 2009-26 Brier .2369 vs v8.8-F .2385 (diff -1.06e-3, 95% CI -1.87..-0.24 on 2019-25); 2026-27 .2294 vs .2353',
 inputs={'preds_abcd':h(AD/'preds_abcd_2008_2026.csv.gz'),'f_features':h(AD/'f_features_2008_2026_dec8.csv.gz')},
 notes='Frozen. starter_gsax60_d uses projected starters (missing -> training mean, i.e. 0 diff). A_goals_logit = logit of Model A Skellam win prob from shrunk season goals for/against (prior 3, k=5), shootout winning goal removed.')
json.dump(R,open(OUT/'model_f89_registry.json','w'),indent=1)
print(pd.Series(R['coef'],index=FEATS).round(3).to_string()); print('n',len(tr),'brier',round(R['same_sample_brier'],4))
