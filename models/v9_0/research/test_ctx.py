"""Walk-forward test of new context features on top of the v8.9 design (Lean7 + A_goals_logit).
Refit each season on prior seasons only. History = 2009-10..2025-26, 2026 = 2026-27 through Dec 7."""
import pandas as pd, numpy as np, sys, warnings; warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
A='/mnt/project-files/models/a_d/'
b=pd.read_csv(A+'preds_abcd_2008_2026.csv.gz')[['gameId','season','x1']].rename(columns={'x1':'A_goals_logit'})
G=pd.read_csv(A+'f_features_2008_2026_dec8.csv.gz').drop(columns=['date','season'])
e=pd.read_csv(A+'eval_all_games.csv.gz')[['gameId','MKT','F_locked']]
d=b.merge(G,on='gameId').merge(e,on='gameId',how='left')
S=pd.read_csv('/tmp/ctx/streaks.csv.gz'); R=pd.read_csv('/tmp/ctx/roster.csv.gz')
d=d.merge(S,on='gameId',how='left').merge(R,on='gameId',how='left')
print('games',len(d),'missing streak',d.streak_c_sd.isna().sum(),'missing roster',d.gs_oracle_rd.isna().sum())
BASE=['xgd_pg_d','gd_pg_d','xg5_share_d','xg5_share_l5_d','b2b_d','special_teams_net_d','starter_gsax60_d','A_goals_logit']
def wf(feats,C=0.1):
    p=pd.Series(np.nan,index=d.index)
    for s in sorted(d.season.unique()):
        if s<2009: continue
        tr=d[d.season<s]; mu,sd=tr[feats].mean(),tr[feats].std()
        X=((tr[feats].fillna(mu))-mu)/sd
        m=LogisticRegression(C=C,max_iter=3000).fit(X,tr.y)
        te=d.season==s; p[te]=m.predict_proba((d.loc[te,feats].fillna(mu)-mu)/sd)[:,1]
    return p,m,feats
H=(d.season>=2009)&(d.season<=2025); S26=d.season==2026; MK=S26&d.MKT.notna()
rng=np.random.default_rng(7)
def ci(p,q,m,B=2000):
    x=(((p-d.y)**2)-((q-d.y)**2))[m].values; bs=[x[rng.integers(0,len(x),len(x))].mean() for _ in range(B)]
    return x.mean()*1000,*(np.percentile(bs,[2.5,97.5])*1000)
br=lambda p,m:((p[m]-d.y[m])**2).mean()
base,_,_=wf(BASE)
print(f'BASE v8.9 design: hist {br(base,H):.4f}  2026 {br(base,S26):.4f} (n={S26.sum()})  mkt-games base {br(base,MK):.4f} MKT {br(d.MKT,MK):.4f} (n={MK.sum()})')
tests={
 'lineup talent, LAST GAME lineup (no news) gameScore':['gs_abs_lag_rd'],'lineup talent, avg last 5 lineups gameScore':['gs_abs_l5_rd'],
 'lineup talent, LAST GAME lineup xGD':['xg_abs_lag_rd'],'lineup talent last game gs+xg':['gs_abs_lag_rd','xg_abs_lag_rd'],
 'lineup talent TONIGHT gs+xg':['gs_abs_rd','xg_abs_rd'],
 'streak (signed, capped 6)':['streak_c_sd'],'hot3/cold3 flags':['hot3_sd','cold3_sd'],
 'last-10 win%':['l10_w_sd'],'last-5 win%':['l5_w_sd'],'last-10 goal diff':['l10_gd_sd'],
 'last-10 luck (G-xG)':['l10_res_sd'],'form gap (L10 - season win%)':['form_gap_sd'],
 'all streak/form':['streak_c_sd','l10_w_sd','l10_res_sd','form_gap_sd'],
 'lineup vs usual, last game (no news) gameScore':['gs_lag_rd'],'lineup vs usual, last game (no news) xGD':['xg_lag_rd'],
 'lineup vs usual, TONIGHT (perfect news) gameScore':['gs_oracle_rd'],'lineup vs usual, TONIGHT (perfect news) xGD':['xg_oracle_rd'],
 'lineup total talent TONIGHT gameScore':['gs_abs_rd'],'lineup total talent TONIGHT xGD':['xg_abs_rd'],
 'both lineup TONIGHT (rel+abs, gs+xg)':['gs_oracle_rd','gs_abs_rd','xg_oracle_rd','xg_abs_rd'],
 'roster churn vs last game':['churn_rd'],
 'rest/travel/tz/games_7d (re-check)':['rest_d','travel_km_d','tz_d','games_7d_d'],
}
rows=[]; P={'base':base}
for k,f in tests.items():
    p,m,ff=wf(BASE+f); P[k]=p
    dh=ci(p,base,H); d6=ci(p,base,S26); dm=ci(p,base,MK) if MK.sum() else (np.nan,)*3
    coef=dict(zip(ff,m.coef_[0].round(3)))
    rows.append(dict(test=k,hist=round(br(p,H),4),d_hist_x1000=round(dh[0],2),hist_ci=f'[{dh[1]:.2f},{dh[2]:.2f}]',
       y2026=round(br(p,S26),4),d_2026_x1000=round(d6[0],2),ci_2026=f'[{d6[1]:.2f},{d6[2]:.2f}]',d_mktgames=round(dm[0],2),
       new_coef=';'.join(f'{x}={coef[x]}' for x in f)))
r=pd.DataFrame(rows); pd.set_option('display.width',300); pd.set_option('display.max_colwidth',80)
print(r.to_string(index=False)); r.to_csv(sys.argv[1],index=False)
pd.DataFrame(P).assign(gameId=d.gameId,season=d.season,y=d.y,MKT=d.MKT).to_csv(sys.argv[2],index=False)
