import os as _os
def _repo():
    d = _os.path.dirname(_os.path.abspath(__file__))
    while not (_os.path.isdir(_os.path.join(d, 'models')) and (_os.path.isdir(_os.path.join(d, 'site')) or _os.path.isdir(_os.path.join(d, 'dashboard_v8_8')))) and _os.path.dirname(d) != d: d = _os.path.dirname(d)
    return d
_R = _os.environ.get('NHL_REPO', _repo()) + '/'  # repo root (was /mnt/project-files/)
_W = _os.environ.get('NHL_WORK', '/tmp' if _R.startswith('/mnt/project-files') else _os.path.join(_R, 'data', 'work')) + '/'  # working data (/tmp/ in the Claude workspace)
import sys, ast, re, math
import pandas as pd, numpy as np
from sklearn.linear_model import LogisticRegression
src=open(sys.argv[1]).read(); CITIES=ast.literal_eval(re.search(r"CITIES=(\{.*?\})\n",src).group(1))
CITIES.setdefault('ARI',CITIES.get('UTA')); 
off=pd.read_csv(sys.argv[2]).set_index('game_id')
d=pd.read_csv(_W+'nhl_hist/all_team_sk.csv.gz')
p=d.pivot_table(index=['gameId','season','gameDate','playerTeam','opposingTeam','home_or_away'],columns='situation',values=['I_F_xGoals','I_F_goals','I_F_faceOffsWon'],fill_value=0).reset_index()
p.columns=['_'.join([c for c in col if c]) for col in p.columns]
o=p[['gameId','playerTeam','I_F_xGoals_5on5','I_F_xGoals_all','I_F_goals_all','I_F_xGoals_5on4','I_F_faceOffsWon_all']].rename(columns={'playerTeam':'opposingTeam','I_F_xGoals_5on5':'xga5','I_F_xGoals_all':'xgaall','I_F_goals_all':'ga','I_F_xGoals_5on4':'pkxga','I_F_faceOffsWon_all':'fol'})
t=p.merge(o,on=['gameId','opposingTeam'])
t['date']=pd.to_datetime(t.gameDate.astype(str))
g=pd.read_csv(_W+'nhl_hist/all_goalie.csv.gz'); g['gsax']=g.xGoals-g.goals
t=t.merge(g.groupby(['gameId','playerTeam']).gsax.sum().rename('tgsax').reset_index(),on=['gameId','playerTeam'],how='left')
st=g.sort_values('icetime').groupby(['gameId','playerTeam']).tail(1)[['gameId','playerTeam','playerId']]
t=t.merge(st,on=['gameId','playerTeam'],how='left')
# goalie career-to-date gsax/60 before this game (shrunk, 600 min prior)
gd=g.merge(t[['gameId','date']].drop_duplicates(),on='gameId').sort_values(['date','gameId'])
gd['cg']=gd.groupby('playerId').gsax.cumsum()-gd.gsax; gd['cm']=gd.groupby('playerId').icetime.cumsum()-gd.icetime
t=t.merge(gd[['gameId','playerId','cg','cm']],on=['gameId','playerId'],how='left')
t['starter_gsax60']=t.cg/(t.cm/60+600)*60
t=t.sort_values(['playerTeam','season','date']).reset_index(drop=True)
grp=t.groupby(['playerTeam','season'])
def cprior(c): return grp[c].cumsum()-t[c]
t['n']=grp.cumcount()
for c in ['I_F_xGoals_5on5','xga5','I_F_xGoals_all','xgaall','I_F_goals_all','ga','I_F_xGoals_5on4','pkxga','I_F_faceOffsWon_all','fol','tgsax']: t['c_'+c]=cprior(c)
n=t.n.replace(0,np.nan)
t['xg5_share']=t.c_I_F_xGoals_5on5/(t.c_I_F_xGoals_5on5+t.c_xga5)
t['xgd_pg']=(t.c_I_F_xGoals_all-t.c_xgaall)/n
t['gd_pg']=(t.c_I_F_goals_all-t.c_ga)/n
t['pp_xg_pg']=t.c_I_F_xGoals_5on4/n; t['pk_xga_pg']=t.c_pkxga/n
t['special_teams_net']=t.pp_xg_pg-t.pk_xga_pg
t['fo_share']=t.c_I_F_faceOffsWon_all/(t.c_I_F_faceOffsWon_all+t.c_fol)
t['team_gsax_pg']=t.c_tgsax/n
r5=lambda c: grp[c].transform(lambda s:s.shift(1).rolling(5,min_periods=3).sum())
a,b=r5('I_F_xGoals_5on5'),r5('xga5'); t['xg5_share_l5']=a/(a+b)
prevd=grp.date.shift(1); t['rest']=((t.date-prevd).dt.days-1).clip(upper=4); t['b2b']=(t.rest==0).astype(float); t.loc[t.rest.isna(),'b2b']=np.nan
t['games_7d']=grp.date.transform(lambda s: pd.Series([(s.iloc[max(0,i-7):i]>s.iloc[i]-pd.Timedelta(days=7)).sum() for i in range(len(s))],index=s.index))
t['venue']=np.where(t.home_or_away=='HOME',t.playerTeam,t.opposingTeam); pv=grp.venue.shift(1)
def km(a,b):
    if a not in CITIES or b not in CITIES or CITIES[a] is None or CITIES[b] is None: return np.nan
    A,B=CITIES[a],CITIES[b];P,Q=map(math.radians,[A[0],B[0]]);dl=math.radians(B[1]-A[1]);x=math.sin((Q-P)/2)**2+math.cos(P)*math.cos(Q)*math.sin(dl/2)**2
    return 6371*2*math.asin(min(1,math.sqrt(x)))
t['travel_km']=[km(a,b) if isinstance(a,str) else np.nan for a,b in zip(pv,t.venue)]
t['tz']=[abs(CITIES[a][2]-CITIES[b][2]) if isinstance(a,str) and CITIES.get(a) and CITIES.get(b) else np.nan for a,b in zip(pv,t.venue)]
t.to_csv(_W+'nhl_hist/team_table.csv.gz',index=False)
F=['xg5_share','xg5_share_l5','xgd_pg','gd_pg','pp_xg_pg','pk_xga_pg','special_teams_net','fo_share','team_gsax_pg','starter_gsax60','rest','b2b','games_7d','travel_km','tz']
H=t[t.home_or_away=='HOME'].set_index('gameId'); A=t[t.home_or_away=='AWAY'].set_index('gameId')
G=H[['season','date','n','I_F_goals_all','ga']+F].join(A[['n']+F],rsuffix='_a')
for f in F: G[f+'_d']=G[f]-G[f+'_a']
G['y']=np.where(G.I_F_goals_all>G.ga,1.,np.where(G.I_F_goals_all<G.ga,0.,np.nan))
G.loc[G.index.isin(off.index),'y']=off.home_win
G=G[(G.n>=5)&(G.n_a>=5)].dropna(subset=['y'])
G.to_csv(_W+'nhl_hist/games_features.csv.gz')
print('games with labels',len(G)); print(G.groupby('season').y.agg(['mean','count']).round(3).T.to_string())
