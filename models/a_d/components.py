"""Component comparison + transplant tests. Walk-forward: every model refit each season on prior seasons only.
Graded on 2009-10..2025-26 (history) and 2026-27 to Dec 7. Experimental variants only; live Model F untouched."""
import pathlib, pandas as pd, numpy as np
from sklearn.linear_model import LogisticRegression
OUT=pathlib.Path(__file__).parent
b=pd.read_csv(OUT/'preds_abcd_2008_2026.csv.gz',parse_dates=['date'])
G=pd.read_csv(OUT/'f_features_2008_2026_dec8.csv.gz',parse_dates=['date']).drop(columns=['date','season'])
d=b.merge(G.drop(columns=['y']),on='gameId',how='inner')
d['n_min']=d[['n_away','n_home']].min(axis=1)
FE=['xg5_share','xg5_share_l5','xgd_pg','gd_pg','pp_xg_pg','pk_xga_pg','special_teams_net','fo_share','team_gsax_pg','rest','b2b','games_7d','travel_km','tz']
F14=[f+'_d' for f in FE]
LEAN7=['xgd_pg_d','gd_pg_d','xg5_share_d','xg5_share_l5_d','b2b_d','special_teams_net_d','starter_gsax60_d']
ren={'x1':'A_goals_logit','x2':'B_xg_logit','x3':'C_goalie_rate','x4':'D_b2b','x5':'D_special_xg'}
d=d.rename(columns=ren); D5=list(ren.values())
def wf(feats,C=0.1,data=d):
    p=pd.Series(np.nan,index=data.index)
    for s in sorted(data.season.unique()):
        if s<2009: continue
        tr=data[data.season<s].dropna(subset=feats); mu,sd=tr[feats].mean(),tr[feats].std()
        m=LogisticRegression(C=C,max_iter=2000).fit((tr[feats]-mu)/sd,tr.y)
        te=data.season==s; p[te]=m.predict_proba((data.loc[te,feats].fillna(mu)-mu)/sd)[:,1]
    return p
H=(d.season>=2009)&(d.season<=2025); S=d.season==2026
def br(p,m): return ((p[m]-d.y[m])**2).mean()
rng=np.random.default_rng(1)
def ci(p,q,m,B=3000):
    x=(((p-d.y)**2)-((q-d.y)**2))[m].values; bs=[x[rng.integers(0,len(x),len(x))].mean() for _ in range(B)]
    return x.mean(),*np.percentile(bs,[2.5,97.5])
P={}
P['HOME']=wf([],) if False else None
hr={s:d[d.season<s].y.mean() for s in d.season.unique()}; P['HOME']=d.season.map(hr)
for k in ['A','B','C']: P[k]=d[k]
P['D_wf']=wf(D5,0.25); P['F_wf']=wf(F14)
rows=[]
def rec(name,group,p,base='F_wf'):
    P[name]=p
    r=dict(variant=name,group=group,brier_hist=br(p,H),brier_2026=br(p,S))
    dm,lo,hi=ci(p,P[base],H); r.update(vs=base,diff_x1000=dm*1000,ci_lo=lo*1000,ci_hi=hi*1000); rows.append(r)
# 1. single components (each alone + home intercept)
for f in D5+F14+['starter_gsax60_d']: rec('solo:'+f,'1 single component',wf([f]),'HOME')
# raw A/B/C probabilities (no refit)
for k in ['A','B','C']: rec('raw model '+k,'1 single component',d[k],'HOME')
# 2. baselines
rec('D (5 feats)','2 baseline',P['D_wf']); rec('F (14 feats)','2 baseline',P['F_wf'])
rec('F Lean7','2 baseline',wf(LEAN7))
# 3. transplants A-D pieces into F
for f in D5: rec('F + '+f,'3 into F',wf(F14+[f]))
rec('F + A,B logits','3 into F',wf(F14+['A_goals_logit','B_xg_logit']))
rec('F + all D5','3 into F',wf(F14+D5))
rec('Lean7 + A_goals_logit','3 into F',wf(LEAN7+['A_goals_logit']))
rec('Lean7 + A,B logits','3 into F',wf(LEAN7+['A_goals_logit','B_xg_logit']))
rec('Lean7 - gd_pg - xgd_pg + A,B logits','3 into F',wf([f for f in LEAN7 if f not in('gd_pg_d','xgd_pg_d')]+['A_goals_logit','B_xg_logit']))
# 4. F pieces into D / ablate D
for f in D5: rec('D - '+f,'4 D ablation',wf([x for x in D5 if x!=f],0.25),'D_wf')
for f in ['starter_gsax60_d','xg5_share_l5_d','xg5_share_d','travel_km_d','rest_d','fo_share_d']: rec('D + '+f,'4 into D',wf(D5+[f],0.25),'D_wf')
rec('D + starter + xg5_l5','4 into D',wf(D5+['starter_gsax60_d','xg5_share_l5_d'],0.25),'D_wf')
# 5. Poisson-model fixes: blend A,B; C with shrunk goalie
rec('raw (A+B)/2','5 Poisson fixes',(d.A+d.B)/2,'D_wf')
R=pd.DataFrame(rows); R.to_csv(OUT/'components_results.csv',index=False)
pd.set_option('display.width',250); print(R.round(4).to_string(index=False))
# early vs late season
print('\nBrier by games played (min of both teams)')
bins=pd.cut(d.n_min,[4,10,20,40,90])
for k in ['A','B','C','D_wf','F_wf','HOME']:
    print(k, d[H].assign(e=(P[k]-d.y)**2).groupby(bins[H],observed=True).e.mean().round(4).to_dict())
print('n by bin',d[H].groupby(bins[H],observed=True).size().to_dict())
best=R.loc[R.group.str.startswith('3')].sort_values('brier_hist').iloc[0].variant
pd.DataFrame({k:P[k] for k in P if P[k] is not None}).assign(gameId=d.gameId,season=d.season,y=d.y).to_csv(OUT/'components_preds.csv.gz',index=False)
print('best transplant',best)
