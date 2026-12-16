import pandas as pd,numpy as np,sys
G=pd.read_csv('/tmp/nhl_work/factor_games.csv',parse_dates=['date'])
G['month']=G.date.dt.strftime('%m'); print('home win rate by month (raw+official labels)'); print(G.groupby('month').y.agg(['mean','count']).round(3))
h=pd.read_csv(sys.argv[1]); y=h.y.values; rng=np.random.default_rng(1)
idx=[rng.integers(0,len(y),len(y)) for _ in range(4000)]
for m in 'ABCD':
    d=0.25-(h[m].values-y)**2
    bs=[d[i].mean() for i in idx]
    print(m,'Brier gain vs coin flip x1000: %.1f (95%% CI %.1f to %.1f)'%(d.mean()*1000,np.percentile(bs,2.5)*1000,np.percentile(bs,97.5)*1000))
d=(h.A.values-y)**2-(h.B.values-y)**2; bs=[d[i].mean() for i in idx]
print('B over A x1000 %.1f (%.1f to %.1f)'%(d.mean()*1000,np.percentile(bs,2.5)*1000,np.percentile(bs,97.5)*1000))
# reg vs OT/SO for late 44
r=pd.read_csv(sys.argv[2]); x=h.merge(r[['id','period']],on='id')
x['ot']=x.period!='REG'
for k,g in x.groupby('ot'): print('OT/SO' if k else 'REG',len(g),{m:round(((g[m]>.5)==g.y).mean(),3) for m in 'ABCD'})
