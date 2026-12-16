import pandas as pd, numpy as np
from sklearn.linear_model import LogisticRegression
G=pd.read_csv('/tmp/nhl_hist/games_features.csv.gz',parse_dates=["date"]).reset_index(drop=True)
F=['xg5_share','xg5_share_l5','xgd_pg','gd_pg','pp_xg_pg','pk_xga_pg','special_teams_net','fo_share','team_gsax_pg','starter_gsax60','rest','b2b','games_7d','travel_km','tz']
D=[f+'_d' for f in F]
G[D]=G[D].astype(float)
tests=list(range(2012,2027))
def run(cols,C=1.0):
    out=[]
    for s in tests:
        tr=G[G.season<s]; te=G[G.season==s]
        if cols:
            tr=tr.dropna(subset=cols); te=te.copy()
            X=tr[cols].values; mu=X.mean(0); sd=X.std(0)+1e-9
            m=LogisticRegression(C=C).fit((X-mu)/sd,tr.y)
            Xt=te[cols].fillna(pd.Series(mu,index=cols)).values  # missing -> neutral mean
            p=m.predict_proba((Xt-mu)/sd)[:,1]
        else: p=np.full(len(te),tr.y.mean())
        out.append(pd.Series(p,index=te.index))
    return pd.concat(out).reindex(G.index)
y=G.y
def sc(p,mask):
    pp=p[mask].clip(1e-6,1-1e-6); yy=y[mask]
    return ((pp-yy)**2).mean(), -(yy*np.log(pp)+(1-yy)*np.log(1-pp)).mean(), ((pp>.5)==yy).mean()
rng=np.random.default_rng(0)
hist=(G.season>=2015)&(G.season<=2025); cur=G.season==2026
base=run([])
def gain(p,mask):
    yy=y[mask].values; d=((base[mask].values-yy)**2-(p[mask].values-yy)**2)
    # block bootstrap by date
    days=G.loc[mask,'date'].values; ud=np.unique(days); idx={u:np.where(days==u)[0] for u in ud}
    bs=[]
    for _ in range(500):
        pick=rng.choice(ud,len(ud)); ii=np.concatenate([idx[u] for u in pick]); bs.append(d[ii].mean())
    return d.mean()*1000,np.percentile(bs,2.5)*1000,np.percentile(bs,97.5)*1000
rows=[]
def add(name,p):
    b,l,a=sc(p,hist); g,lo,hi=gain(p,hist); b2,l2,a2=sc(p,cur)
    rows.append(dict(factor=name,brier_2015_25=round(b,4),logloss_2015_25=round(l,4),acc_2015_25=round(a,3),gain_x1000=round(g,2),ci_lo=round(lo,2),ci_hi=round(hi,2),brier_2026=round(b2,4),acc_2026=round(a2,3)))
add('home-ice only (prior seasons rate)',base)
coin=pd.Series(0.5,index=G.index); add('coin flip',coin)
for f in F: add(f,run([f+'_d']))
add('xG5 share + goalie + special teams + rest',run(['xg5_share_d','starter_gsax60_d','special_teams_net_d','rest_d','b2b_d'],C=1))
add('all 15 factors',run(D,C=0.1))
add('xgd_pg + starter goalie',run(['xgd_pg_d','starter_gsax60_d']))
R=pd.DataFrame(rows); print('test games 2015-25:',hist.sum(),' 2026:',cur.sum()); print(R.to_string(index=False))
R.to_csv('/tmp/nhl_hist/factor_results_2008_2026.csv',index=False)
# coefficients of combined model trained on all <2026
cols=['xgd_pg_d','starter_gsax60_d','special_teams_net_d','rest_d','b2b_d','travel_km_d','fo_share_d','gd_pg_d']
tr=G[G.season<2026].dropna(subset=cols); X=tr[cols].values; mu=X.mean(0); sd=X.std(0)
m=LogisticRegression(C=1).fit((X-mu)/sd,tr.y); print('std coefs',dict(zip(cols,np.round(m.coef_[0],3))),'intercept',round(m.intercept_[0],3),'n',len(tr))
# calibration of xgd model 2015-25
p=run(['xgd_pg_d','starter_gsax60_d'])[hist]; b=pd.cut(p,[0,.35,.4,.45,.5,.55,.6,.65,.7,1]); print(pd.DataFrame({'pred':p,'y':y[hist]}).groupby(b,observed=True).agg(pred=('pred','mean'),actual=('y','mean'),n=('y','size')).round(3))
