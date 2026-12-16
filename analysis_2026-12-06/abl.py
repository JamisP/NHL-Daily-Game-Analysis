import pandas as pd, numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
G=pd.read_csv('/mnt/project-files/analysis_2026-11-30/games_features_2008_2026.csv.gz')
FULL=['xg5_share','xg5_share_l5','xgd_pg','gd_pg','pp_xg_pg','pk_xga_pg','special_teams_net','fo_share','team_gsax_pg','rest','b2b','games_7d','travel_km','tz']
sets={'F_team (14)':FULL,'F_starter (15)':FULL+['starter_gsax60'],
'Lean 6: xgd,gd,xg5,xg5_l5,b2b,ST net':['xgd_pg','gd_pg','xg5_share','xg5_share_l5','b2b','special_teams_net'],
'Lean 7: + starter goalie':['xgd_pg','gd_pg','xg5_share','xg5_share_l5','b2b','special_teams_net','starter_gsax60'],
'Drop schedule/travel (no rest,g7d,travel,tz)':[f for f in FULL if f not in ['rest','games_7d','travel_km','tz']],
'Core 3: xgd,gd,xg5':['xgd_pg','gd_pg','xg5_share'],'Intercept only':[]}
def run(trs,tes):
    out=[]
    for name,fs in sets.items():
        cols=[f+'_d' for f in fs]
        tr=G[G.season.isin(trs)].dropna(subset=cols+['y']); te=G[G.season.isin(tes)].dropna(subset=cols+['y'])
        if fs:
            m=make_pipeline(StandardScaler(),LogisticRegression(C=0.1,max_iter=1000)).fit(tr[cols],tr.y); p=m.predict_proba(te[cols])[:,1]
        else: p=np.full(len(te),tr.y.mean())
        y=te.y.values; out.append(dict(set=name,k=len(fs),n=len(te),brier=((p-y)**2).mean(),logloss=-(y*np.log(p)+(1-y)*np.log(1-p)).mean(),acc=((p>.5)==(y==1)).mean()))
    return pd.DataFrame(out)
print('train 2008-2021, test 2022-2025'); print(run(range(2008,2022),range(2022,2026)).round(4).to_string())
print('train 2008-2025, test 2026 (to Nov 24)'); print(run(range(2008,2026),[2026]).round(4).to_string())
cols=[f+'_d' for f in FULL+['starter_gsax60']]
print(G[G.season>=2015][cols].corr().round(2).to_string())
print(G.groupby('season').y.mean().round(3).tail(6))
