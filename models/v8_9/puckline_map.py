"""Map Model F v8.9 home-win probability to puck-line probabilities, from walk-forward history.
P(home wins by 2+) and P(away wins by 2+), each a logistic in logit(p_home), fit on 2015-16..2025-26 games
(walk-forward 'Lean7 + A_goals_logit' predictions from models/a_d/components_preds.csv.gz; margins from MoneyPuck goals,
shootout games = margin 0). Writes puckline_map.json."""
import json, pathlib, numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
AD=pathlib.Path('/mnt/project-files/models/a_d'); OUT=pathlib.Path(__file__).parent
P=pd.read_csv(AD/'components_preds.csv.gz')
col=[c for c in P.columns if c.startswith('Lean7 + A_goals_logit')][0]
G=pd.read_csv(AD/'f_features_2008_2026_dec8.csv.gz',usecols=['gameId','I_F_goals_all','ga'])
d=P[['gameId','season',col]].merge(G,on='gameId').dropna(); d=d[(d.season>=2015)&(d.season<=2025)]
d['m']=d.I_F_goals_all-d.ga; x=np.log(d[col]/(1-d[col])).values.reshape(-1,1)
out={'source_pred':col,'n':int(len(d)),'window':'2015-16..2025-26'}
for k,y in [('home_by2',(d.m>=2)),('away_by2',(d.m<=-2))]:
    m=LogisticRegression(C=1e6,max_iter=1000).fit(x,y); p=m.predict_proba(x)[:,1]
    out[k]={'a':float(m.intercept_[0]),'b':float(m.coef_[0][0]),'brier':float(((p-y)**2).mean()),'base_rate':float(y.mean())}
json.dump(out,open(OUT/'puckline_map.json','w'),indent=1); print(json.dumps(out,indent=1))
for ph in [.35,.5,.6,.7]:
    z=np.log(ph/(1-ph)); f=lambda k:1/(1+np.exp(-(out[k]['a']+out[k]['b']*z)))
    print(ph,'home -1.5',round(f('home_by2'),3),'away -1.5',round(f('away_by2'),3))
