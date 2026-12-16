"""Lineup-strength features from MoneyPuck skater game logs (situation all).
Player value = pre-game shrunk per-game rating: current season to date + 0.5*last season + 0.25*two seasons ago,
shrunk toward a replacement level with k=10 games. Two ratings: gameScore and on-ice xG diff.
Team-game features (pre-game knowledge noted):
  *_oracle : tonight's actual dressed lineup minus team's season-to-date average lineup (needs tonight's lineup = perfect news)
  *_lag    : previous game's lineup minus season average before that (knowable with no news)
  *_abs    : tonight's actual lineup total, not relative (oracle)
  churn    : skaters tonight who did not dress in the team's previous game (oracle)"""
import sys, pandas as pd, numpy as np
M={'L.A':'LAK','N.J':'NJD','S.J':'SJS','T.B':'TBL'}
d=pd.read_csv(sys.argv[1]); d['team']=d.playerTeam.replace(M)
d=d[d.icetime>0].sort_values(['playerId','gameDate','gameId'])
d['xgd']=d.OnIce_F_xGoals-d.OnIce_A_xGoals
for m in ['gameScore','xgd']:
    g=d.groupby(['playerId','season'])[m]
    d[m+'_cb']=g.cumsum()-d[m]
d['n_cb']=d.groupby(['playerId','season']).cumcount()
tot=d.groupby(['playerId','season']).agg(gs=('gameScore','sum'),xg=('xgd','sum'),n=('gameScore','size')).reset_index()
for lag,w in [(1,.5),(2,.25)]:
    p=tot.assign(season=tot.season+lag).rename(columns={'gs':f'gs{lag}','xg':f'xg{lag}','n':f'n{lag}'})
    d=d.merge(p,on=['playerId','season'],how='left')
d=d.fillna({c:0 for c in ['gs1','xg1','n1','gs2','xg2','n2']})
K=10
rep_gs=d.gameScore.quantile(.3); rep_xg=d.xgd.quantile(.4)
N=d.n_cb+.5*d.n1+.25*d.n2
d['v_gs']=(d.gameScore_cb+.5*d.gs1+.25*d.gs2+K*rep_gs)/(N+K)
d['v_xg']=(d.xgd_cb+.5*d.xg1+.25*d.xg2+K*rep_xg)/(N+K)
print('replacement',rep_gs,rep_xg)
tg=d.groupby(['gameId','season','gameDate','team','home_or_away']).agg(L_gs=('v_gs','sum'),L_xg=('v_xg','sum'),ids=('playerId',lambda s:frozenset(s))).reset_index()
tg=tg.sort_values(['team','season','gameDate','gameId'])
out=[]
for (tm,s),g in tg.groupby(['team','season']):
    g=g.copy()
    for m in ['gs','xg']:
        L=g['L_'+m]; base=L.shift().expanding().mean()
        g[m+'_oracle']=L-base; g[m+'_abs']=L
        g[m+'_lag']=(L-base).shift()
        g[m+'_abs_lag']=L.shift(); g[m+'_abs_l5']=L.shift().rolling(5,min_periods=1).mean()
    prev=g.ids.shift(); g['churn']=[len(a-b) if isinstance(b,frozenset) else np.nan for a,b in zip(g.ids,prev)]
    out.append(g.drop(columns='ids'))
tg=pd.concat(out)
cols=['gs_oracle','gs_abs','gs_lag','xg_oracle','xg_abs','xg_lag','churn','gs_abs_lag','gs_abs_l5','xg_abs_lag','xg_abs_l5']
h=tg[tg.home_or_away=='HOME'].set_index('gameId')[cols]; a=tg[tg.home_or_away=='AWAY'].set_index('gameId')[cols]
o=h.join(a,rsuffix='_a',how='inner')
for c in cols: o[c+'_rd']=o[c]-o[c+'_a']
o.reset_index().to_csv(sys.argv[2],index=False); print(len(o)); print(o.describe().T[['mean','std']].round(3))
