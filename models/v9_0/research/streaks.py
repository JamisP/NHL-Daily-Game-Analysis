"""Team-level streak / form features from MoneyPuck all_teams.csv (situation all, regular season).
All pre-game: each team-game uses only that team's earlier games in the same season."""
import sys, pandas as pd, numpy as np
M={'L.A':'LAK','N.J':'NJD','S.J':'SJS','T.B':'TBL'}
t=pd.read_csv(sys.argv[1],usecols=['season','gameId','playerTeam','opposingTeam','home_or_away','gameDate','situation','goalsFor','goalsAgainst','xGoalsFor','xGoalsAgainst'])
t=t[(t.situation=='all')&((t.gameId//10000)%100==2)].copy()
t['team']=t.playerTeam.replace(M); t=t.drop_duplicates(['gameId','team']).sort_values(['team','season','gameDate','gameId'])
t['w']=np.where(t.goalsFor>t.goalsAgainst,1.0,np.where(t.goalsFor<t.goalsAgainst,0.0,0.5))  # tie = shootout, winner unknown in MP
t['res']=t.goalsFor-t.goalsAgainst-(t.xGoalsFor-t.xGoalsAgainst)   # finishing+goaltending 'luck' in the game
def per(g):
    w=g.w.values; s=np.zeros(len(w)); cur=0
    for i in range(len(w)):
        s[i]=cur
        if w[i]==1: cur=cur+1 if cur>0 else 1
        elif w[i]==0: cur=cur-1 if cur<0 else -1
    g=g.assign(streak=s)
    sh=g.w.shift(); g['l10_w']=sh.rolling(10,min_periods=3).mean(); g['l5_w']=sh.rolling(5,min_periods=3).mean()
    g['l10_res']=g.res.shift().rolling(10,min_periods=3).mean()
    g['l10_gd']=(g.goalsFor-g.goalsAgainst).shift().rolling(10,min_periods=3).mean()
    g['szn_w']=sh.expanding().mean()
    g['form_gap']=g.l10_w-g.szn_w      # recent win% vs season win%
    return g
t=t.groupby(['team','season'],group_keys=False).apply(per)
t['streak_c']=t.streak.clip(-6,6)
t['hot3']=(t.streak>=3).astype(float); t['cold3']=(t.streak<=-3).astype(float)
cols=['streak_c','hot3','cold3','l10_w','l5_w','l10_res','l10_gd','form_gap']
h=t[t.home_or_away=='HOME'].set_index('gameId')[cols]; a=t[t.home_or_away=='AWAY'].set_index('gameId')[cols]
o=h.join(a,rsuffix='_a',how='inner')
for c in cols: o[c+'_sd']=o[c]-o[c+'_a']
o.reset_index().to_csv(sys.argv[2],index=False); print(len(o)); print(o.describe().T[['mean','std']].round(3))
