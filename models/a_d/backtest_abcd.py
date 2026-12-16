"""Walk-forward backtest of Models A-D, 2008-09 .. 2026-27 (through 2026-12-07).
Inputs: /tmp/agg/team_sk.csv.gz + goalie.csv.gz (built by agg.py from MoneyPuck game logs incl. Dec 8 upload),
official 2026-27 results. Output: preds_abcd_2008_2026.csv.gz (one row per graded game).
A,B,C: exact v8.5 formulas, season-to-date data strictly before game day.
D_wf: same 5 features, StandardScaler+LogReg(C=.25), refit each season on all PRIOR seasons only.
D_arch: archived handoff weights (fit on 207 games of 2026-27 before Nov 13). Only out-of-sample from 2026-11-13."""
import sys, json, pathlib; sys.path.insert(0,str(pathlib.Path(__file__).parent))
import pandas as pd, numpy as np
from abcd_engine import build_team_table, make_feature_fn, XCOLS
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
P='/mnt/project-files/'; OUT=pathlib.Path(__file__).parent
sk=pd.read_csv('/tmp/agg/team_sk.csv.gz'); gl=pd.read_csv('/tmp/agg/goalie.csv.gz')
sk['date']=pd.to_datetime(sk.gameDate.astype(str))
# Data repair: MoneyPuck 2011-13 Arizona home games list ARI as AWAY and as its own opponent (106 games).
# The opponent row in those games is AWAY, so ARI is the home team. Other inconsistent games (2) are dropped.
pair=sk.groupby('gameId').playerTeam.agg(lambda x:tuple(sorted(set(x))))
bad=sk[(sk.playerTeam=='ARI')&(sk.opposingTeam=='ARI')].gameId.unique()
for gid in bad:
    other=[t for t in pair[gid] if t!='ARI'][0]
    m=(sk.gameId==gid)&(sk.playerTeam=='ARI'); sk.loc[m,'opposingTeam']=other; sk.loc[m,'home_or_away']='HOME'
a=sk[sk.situation=='all']; chk=a.groupby('gameId').agg(n=('playerTeam','size'),h=('home_or_away',lambda x:tuple(sorted(x))))
okg=chk[(chk.n==2)&(chk.h==('AWAY','HOME'))].index
print('dropped inconsistent games',chk.index.difference(okg).tolist()); sk=sk[sk.gameId.isin(okg)]
off=pd.read_csv(P+'analysis_2026-11-30/nhl_official_results_2026-27_through_2026-12-07.csv')
off['date']=pd.to_datetime(off.game_date_et)
rows=[]
for season in sorted(sk.season.unique()):
    t=build_team_table(sk[sk.season==season], gl[gl.season==season])
    if season==2026:
        o=off.copy(); so=o.last_period_type=='SO'
        # remove shootout deciding goal from scoring inputs (as handoff history.csv does)
        o['ag']=np.where(so&(o.away_score>o.home_score),o.away_score-1,o.away_score)
        o['hg']=np.where(so&(o.home_score>o.away_score),o.home_score-1,o.home_score)
        hx=pd.concat([o.rename(columns={'away':'team','ag':'gf','hg':'ga'})[['date','team','gf','ga']],o.rename(columns={'home':'team','hg':'gf','ag':'ga'})[['date','team','gf','ga']]])
        games=o.rename(columns={'game_id':'gameId'})[['gameId','date','away','home','home_win','last_period_type']].rename(columns={'home_win':'y'})
    else:
        hx=t.rename(columns={'playerTeam':'team'})[['date','team','gf','ga']]   # MoneyPuck goals: shootout goals not counted
        h=t[t.home_or_away=='HOME']
        games=pd.DataFrame(dict(gameId=h.gameId,date=h.date,away=h.opposingTeam,home=h.playerTeam,y=np.where(h.gf>h.ga,1.,np.where(h.gf<h.ga,0.,np.nan)),last_period_type=np.where(h.gf==h.ga,'SO_unknown','REG/OT')))
        games=games.dropna(subset=['y'])   # shootout winners unknown historically -> not graded (still used as scoring history)
    f=make_feature_fn(t,hx)
    for g in games.itertuples():
        x=f(g.away,g.home,g.date)
        if x is None or min(x['n_away'],x['n_home'])<5: continue
        rows.append(dict(gameId=g.gameId,season=season,date=g.date,away=g.away,home=g.home,y=int(g.y),ptype=g.last_period_type,**x))
    print(season,len(rows),flush=True)
b=pd.DataFrame(rows)
# D walk-forward by season
b['D_wf']=np.nan
for s in sorted(b.season.unique())[1:]:
    tr=b[b.season<s]; m=make_pipeline(StandardScaler(),LogisticRegression(C=0.25,max_iter=1000)).fit(tr[XCOLS].values,tr.y)
    b.loc[b.season==s,'D_wf']=m.predict_proba(b.loc[b.season==s,XCOLS].values)[:,1]
W=json.load(open(OUT/'handoff_v8_5'/'model_D_weights.json'))
z=(b[XCOLS].values-np.array(W['mean']))/np.array(W['scale']); b['D_arch']=1/(1+np.exp(-(W['intercept']+z@np.array(W['coefficients']))))
b.to_csv(OUT/'preds_abcd_2008_2026.csv.gz',index=False); print('rows',len(b))
