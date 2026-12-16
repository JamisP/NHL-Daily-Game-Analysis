import sys, json, os, pandas as pd, numpy as np
html,date,f89_csv=sys.argv[1:4]; B='/mnt/project-files/betting/v2/'
s=open(html).read(); i=s.index('const d=')+len('const d='); d,e=json.JSONDecoder().raw_decode(s[i:])
pf=B+f'plan_{date}.json'; plan=json.load(open(pf)) if os.path.exists(pf) else None
hist=[]
if os.path.exists(B+'plan_graded.csv'):
    g=pd.read_csv(B+'plan_graded.csv'); g=g[g.result!='pending']
    for dt,x in g.groupby('date_et'): hist.append(dict(date=dt,bets=int(len(x)),wins=int((x.result=='win').sum()),staked=float(x.stake.sum()),profit=round(float(x.profit.sum()),2)))
f=pd.read_csv(f89_csv,dtype={'game_id':str}) if os.path.exists(f89_csv) else None
d['f89']={'date':date,'games':{f"{r.away}-{r.home}":dict(p=float(r.F89_home),pt=float(r.F89_no_starter_home)) for r in f.itertuples()} if f is not None else {}}
d['betplan']=dict(plan=plan,history=hist)
V='/mnt/project-files/models/v9_0/'; f90=next((V+x for x in [f'forecast_log_v9_0_{date}_r1300.csv',f'forecast_log_v9_0_{date}.csv'] if os.path.exists(V+x)),None)
d['f90']={'date':date,'source':os.path.basename(f90) if f90 else None,'games':{f"{r.away}-{r.home}":float(r.F90_home) for r in pd.read_csv(f90).itertuples()} if f90 else {}}
s=s[:i]+json.dumps(d,separators=(',',':')).replace('</','<\\/')+s[i+e:]
open(html,'w').write(s); print('betplan picks',len(plan['picks']) if plan else None,'history',len(hist))
