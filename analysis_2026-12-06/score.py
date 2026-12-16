import pandas as pd, numpy as np, glob
P='/mnt/project-files/'
r=pd.read_csv(P+'models/v8_8/results_log_v8_8.csv',dtype={'game_id':str})
d5=[('2026020464','DET','BOS',3,6,'REG'),('2026020465','FLA','MTL',2,4,'REG'),('2026020466','CBJ','NSH',2,1,'REG'),('2026020467','NJD','PIT',7,4,'REG'),('2026020468','WSH','CGY',10,3,'REG'),('2026020469','TBL','OTT',0,4,'REG'),('2026020470','COL','NYR',4,3,'OT'),('2026020471','TOR','CAR',3,4,'OT'),('2026020472','WPG','VGK',2,3,'REG'),('2026020473','PHI','MIN',1,2,'REG'),('2026020474','UTA','LAK',1,4,'REG'),('2026020475','DAL','VAN',5,2,'REG')]
f5=pd.read_csv(P+'models/v8_8/forecast_log_v8_8_2026-12-05.csv',dtype={'game_id':str}).set_index('game_id')
rows=[]
for gid,a,h,as_,hs,pt in d5:
    rows.append(dict(game_id=gid,game_date_et='2026-12-05',away=a,home=h,away_score=as_,home_score=hs,last_period_type=pt,home_win=int(hs>as_),F_team=f5.loc[gid,'F_team_home'],F_starter=f5.loc[gid,'F_starter_scenario_home']))
r=pd.concat([r,pd.DataFrame(rows)],ignore_index=True).drop_duplicates("game_id",keep="first").reset_index(drop=True)
# 1pm revisions for F_starter
rev={}
for fn in glob.glob(P+'models/v8_8/forecast_log_v8_8_*_r1300.csv'):
    x=pd.read_csv(fn,dtype={'game_id':str}); rev.update(dict(zip(x.game_id,x.F_starter_scenario_home)))
r['F_starter_1pm']=r.game_id.map(rev)
# market: latest snapshot per game, avg no-vig across books & FD/DK
mk=[]
for fn in sorted(glob.glob(P+'odds/v1/output/nhl_model_vs_market_*.csv')):
    x=pd.read_csv(fn,dtype={'game_id':str}); mk.append(x)
mk=pd.concat(mk); mk=mk.sort_values('odds_retrieved_utc').groupby(['game_id','book']).tail(1)
r['MKT']=r.game_id.map(mk.groupby('game_id').book_no_vig_home.mean())
r['MKT_fddk']=r.game_id.map(mk[mk.book.isin(['fanduel','draftkings'])].groupby('game_id').book_no_vig_home.mean())
r['odds_time']=r.game_id.map(mk.groupby('game_id').odds_retrieved_utc.max())
r['HOME']=0.535  # always-home baseline (2015-25 home rate approx)
r.to_csv('graded.csv',index=False)
y=r.home_win
def sc(col,mask=None):
    m=r[col].notna() if mask is None else (r[col].notna()&mask)
    p=r.loc[m,col].astype(float); yy=y[m]; n=len(p)
    if n==0: return None
    w=((p>.5)==(yy==1)).sum()
    br=((p-yy)**2).mean(); ll=-(yy*np.log(p)+(1-yy)*np.log(1-p)).mean()
    return dict(model=col,n=n,W=w,L=n-w,acc=w/n,brier=br,logloss=ll)
print('ALL games n=',len(r),'home wins',y.sum())
out=[sc(c) for c in ['F_team','F_starter','F_starter_1pm','MKT','MKT_fddk','A','B','C','D','HOME']]
print(pd.DataFrame([o for o in out if o]).round(4).to_string())
m=r.MKT.notna()
print('\nhead-to-head on games with market n=',m.sum())
print(pd.DataFrame([sc(c,m) for c in ['F_team','F_starter','MKT','MKT_fddk','HOME']]).round(4).to_string())
m5=r.A.notna()
print('\nNov30 5 games'); print(pd.DataFrame([sc(c,m5) for c in ['F_team','F_starter','A','B','C','D','MKT']]).round(4).to_string())
# bootstrap F vs MKT brier diff
rng=np.random.default_rng(0); rr=r[m]; dd=((rr.F_team-rr.home_win)**2-(rr.MKT-rr.home_win)**2).values
bs=[rng.choice(dd,len(dd)).mean() for _ in range(5000)]
print('\nF-MKT brier diff',dd.mean().round(4),np.percentile(bs,[2.5,97.5]).round(4))
dd2=((r.F_team-y)**2-0.25).values; bs=[rng.choice(dd2,len(dd2)).mean() for _ in range(5000)]
print('F-coin brier diff',dd2.mean().round(4),np.percentile(bs,[2.5,97.5]).round(4))
# calibration bins F_team (favorite prob)
r['fav']=np.maximum(r.F_team,1-r.F_team); r['favwin']=np.where(r.F_team>=.5,y,1-y)
r['bin']=pd.cut(r.fav,[.5,.55,.6,.7,.85])
print(r.groupby('bin').agg(n=('fav','size'),pred=('fav','mean'),actual=('favwin','mean')).round(3))
r['mfav']=np.maximum(r.MKT,1-r.MKT); r['mfavwin']=np.where(r.MKT>=.5,y,1-y); r['mbin']=pd.cut(r.mfav,[.5,.55,.6,.7,.85])
print(r[m].groupby('mbin').agg(n=('mfav','size'),pred=('mfav','mean'),actual=('mfavwin','mean')).round(3))
# edge: model minus market
rr=r[m].copy(); rr['edge']=rr.F_team-rr.MKT
rr['side']=np.where(rr.edge>0,'home','away'); rr['sidewin']=np.where(rr.edge>0,rr.home_win,1-rr.home_win)
for t in [0,.03,.05]:
    s=rr[rr.edge.abs()>=t]; print('edge>=',t,'n',len(s),'model-side wins',s.sidewin.sum())
print('agree on pick',((rr.F_team>.5)==(rr.MKT>.5)).sum(),'of',len(rr))
dis=rr[(rr.F_team>.5)!=(rr.MKT>.5)]; print(dis[['game_date_et','away','home','F_team','MKT','home_win']])
print('mean |edge|',rr.edge.abs().mean().round(3),'mean edge',rr.edge.mean().round(3), 'corr',np.corrcoef(rr.F_team,rr.MKT)[0,1].round(3))
print('mean F home', r.F_team.mean().round(3),'mean MKT home',rr.MKT.mean().round(3),'actual home rate',y.mean().round(3))
print('F_team vs F_starter corr',np.corrcoef(r.F_team,r.F_starter)[0,1].round(3),'max abs diff',(r.F_team-r.F_starter).abs().max(), 'mean abs',(r.F_team-r.F_starter).abs().mean().round(3))
print('picks differ F_team vs F_starter',((r.F_team>.5)!=(r.F_starter>.5)).sum())
print(rr.sort_values('edge')[['game_date_et','away','home','F_team','MKT','edge','home_win']].round(3).to_string())
# by day
r['Fc']=((r.F_team>.5)==(y==1)).astype(int); r['Mc']=np.where(r.MKT.notna(),((r.MKT>.5)==(y==1)).astype(int),np.nan)
print(r.groupby('game_date_et').agg(n=('Fc','size'),F=('Fc','sum'),M=('Mc','sum'),mkt_n=('MKT','count'),hw=('home_win','sum')))
print('OT/SO games',(r.last_period_type!='REG').sum())
