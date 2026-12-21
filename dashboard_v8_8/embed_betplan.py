"""Adds the bet plan and the v8.9 / v9.0 forecasts to the dashboard's data file (data.json).
Usage: python3 -I embed_betplan.py <data.json> <date> <v8.9 forecast csv>
Sets d.betplan (betting/v2/plan_<date>.json and graded plan history), d.f89 and d.f90 (models/v9_0 forecast, if any)."""
import os as _os
def _repo():
    d = _os.path.dirname(_os.path.abspath(__file__))
    while not (_os.path.isdir(_os.path.join(d, 'models')) and (_os.path.isdir(_os.path.join(d, 'site')) or _os.path.isdir(_os.path.join(d, 'dashboard_v8_8')))) and _os.path.dirname(d) != d: d = _os.path.dirname(d)
    return d
_R = _os.environ.get('NHL_REPO', _repo()) + '/'  # repo root (was /mnt/project-files/)
_W = _os.environ.get('NHL_WORK', '/tmp' if _R.startswith('/mnt/project-files') else _os.path.join(_R, 'data', 'work')) + '/'  # working data (/tmp/ in the Claude workspace)
import sys, json, math, os, pandas as pd, numpy as np
path,date,f89_csv=sys.argv[1:4]; B=_R+'betting/v2/'
d=json.load(open(path))
pf=B+f'plan_{date}.json'; plan=json.load(open(pf)) if os.path.exists(pf) else None
hist=[]
if os.path.exists(B+'plan_graded.csv'):
    g=pd.read_csv(B+'plan_graded.csv'); g=g[g.result!='pending']
    for dt,x in g.groupby('date_et'): hist.append(dict(date=dt,bets=int(len(x)),wins=int((x.result=='win').sum()),staked=float(x.stake.sum()),profit=round(float(x.profit.sum()),2)))
f=pd.read_csv(f89_csv,dtype={'game_id':str}) if os.path.exists(f89_csv) else None
d['f89']={'date':date,'games':{f"{r.away}-{r.home}":dict(p=float(r.F89_home),pt=float(r.F89_no_starter_home)) for r in f.itertuples()} if f is not None else {}}
d['betplan']=dict(plan=plan,history=hist)
V=_R+'models/v9_0/'; f90=next((V+x for x in [f'forecast_log_v9_0_{date}_r1300.csv',f'forecast_log_v9_0_{date}.csv'] if os.path.exists(V+x)),None)
d['f90']={'date':date,'source':os.path.basename(f90) if f90 else None,'games':{f"{r.away}-{r.home}":float(r.F90_home) for r in pd.read_csv(f90).itertuples()} if f90 else {}}
def clean(x):
    if isinstance(x,float) and not math.isfinite(x): return None
    if isinstance(x,dict): return {k:clean(v) for k,v in x.items()}
    if isinstance(x,list): return [clean(v) for v in x]
    return x
tmp=path+'.tmp'; json.dump(clean(d),open(tmp,'w'),separators=(',',':'),allow_nan=False); os.replace(tmp,path)
print('betplan picks',len(plan['picks']) if plan else None,'history',len(hist))
