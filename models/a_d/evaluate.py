"""Score A-D against Model F and the market on the same games. Writes eval_*.csv and prints tables.
F_wf = Model F's feature set and settings (14 home-minus-away factors, standardized, LogReg C=0.1),
refit each season on prior seasons only (the live F registry was fit on 2008..2026-11-24, so it is in-sample historically).
F_locked = the actual locked F_team forecasts (results_log_v8_8.csv), Nov 30 onward. Model F files are only read."""
import glob, pathlib, pandas as pd, numpy as np
from sklearn.linear_model import LogisticRegression
P='/mnt/project-files/'; OUT=pathlib.Path(__file__).parent
b=pd.read_csv(OUT/'preds_abcd_2008_2026.csv.gz',parse_dates=['date'])
G=pd.read_csv(OUT/'f_features_2008_2026_dec8.csv.gz',parse_dates=['date'])
FE=['xg5_share','xg5_share_l5','xgd_pg','gd_pg','pp_xg_pg','pk_xga_pg','special_teams_net','fo_share','team_gsax_pg','rest','b2b','games_7d','travel_km','tz']
cols=[f+'_d' for f in FE]; G['F_wf']=np.nan
for s in sorted(G.season.unique())[1:]:
    tr=G[G.season<s].dropna(subset=cols); mu,sd=tr[cols].mean(),tr[cols].std()
    m=LogisticRegression(C=0.1).fit((tr[cols]-mu)/sd,tr.y)
    X=G.loc[G.season==s,cols].fillna(mu); G.loc[G.season==s,'F_wf']=m.predict_proba((X-mu)/sd)[:,1]
b=b.merge(G[['gameId','F_wf']],on='gameId',how='left')
# walk-forward always-home baseline: prior seasons' home win rate
hr={s:b[b.season<s].y.mean() for s in b.season.unique()}; b['HOME']=b.season.map(hr)
rl=pd.read_csv(P+'models/v8_8/results_log_v8_8.csv'); b['F_locked']=b.gameId.map(dict(zip(rl.game_id,rl.F_team)))
mk=pd.concat([pd.read_csv(f) for f in sorted(glob.glob(P+'odds/v1/output/nhl_model_vs_market_*.csv'))])
mk=mk.sort_values('odds_retrieved_utc').groupby(['game_id','book']).tail(1); b['MKT']=b.gameId.map(mk.groupby('game_id').book_no_vig_home.mean())
b.to_csv(OUT/'eval_all_games.csv.gz',index=False)
def sc(d,c):
    p=d[c].clip(1e-8,1-1e-8); y=d.y; w=int(((p>.5)==(y==1)).sum()); n=len(d)
    return dict(model=c,n=n,W=w,L=n-w,acc=w/n,brier=((p-y)**2).mean(),logloss=-(y*np.log(p)+(1-y)*np.log(1-p)).mean())
def table(d,models,title):
    d=d.dropna(subset=models); t=pd.DataFrame([sc(d,c) for c in models]).round(4)
    print(f'\n== {title}: {len(d)} games, {d.date.min().date()} to {d.date.max().date()}'); print(t.to_string(index=False)); t.insert(0,'window',title); return t
rng=np.random.default_rng(0)
def bdiff(d,a,c,B=4000):
    d=d.dropna(subset=[a,c]); x=((d[a]-d.y)**2-(d[c]-d.y)**2).values
    bs=[x[rng.integers(0,len(x),len(x))].mean() for _ in range(B)]; return round(x.mean(),5),np.percentile(bs,[2.5,97.5]).round(5)
out=[]
H=b[(b.season>=2009)&(b.season<=2025)]
out.append(table(H,['A','B','C','D_wf','D_arch','F_wf','HOME'],'Historical 2009-10..2025-26'))
for a in ['A','B','C','D_wf']: print('brier',a,'minus F_wf',*bdiff(H,a,'F_wf'))
print('brier B minus A',*bdiff(H,'B','A'),' C minus B',*bdiff(H,'C','B'),' D_wf minus B',*bdiff(H,'D_wf','B'))
ps=pd.DataFrame([dict(season=s,n=len(x),**{c:round(((x[c]-x.y)**2).mean(),4) for c in ['A','B','C','D_wf','F_wf','HOME']}) for s,x in H.dropna(subset=['F_wf']).groupby('season')])
print('\nBrier by season'); print(ps.to_string(index=False)); ps.to_csv(OUT/'eval_by_season.csv',index=False)
print('season wins (lowest Brier among A,B,C,D_wf,F_wf):',ps[['A','B','C','D_wf','F_wf']].idxmin(axis=1).value_counts().to_dict())
S=b[b.season==2026]
out.append(table(S,['A','B','C','D_wf','F_wf','HOME'],'2026-27 season to Dec 7'))
out.append(table(S[S.date>='2026-11-13'],['A','B','C','D_wf','D_arch','F_wf','HOME'],'2026-27 from Nov 13 (D_arch out of sample)'))
N=S[S.date>='2026-11-30']
out.append(table(N,['A','B','C','D_arch','D_wf','F_locked','F_wf','HOME'],'Nov 30-Dec 7 (new, not graded before)'))
out.append(table(N,['A','B','C','D_arch','D_wf','F_locked','F_wf','MKT'],'Nov 30-Dec 7 with market odds'))
for a in ['A','B','C','D_arch']: print('brier',a,'minus F_locked',*bdiff(N,a,'F_locked'),' minus MKT',*bdiff(N,a,'MKT'))
pd.concat(out).to_csv(OUT/'eval_summary.csv',index=False)
# by day, fresh window
N2=N.copy()
for c in ['A','B','C','D_arch','F_locked','MKT']: N2[c+'_hit']=np.where(N2[c].notna(),((N2[c]>.5)==(N2.y==1)).astype(float),np.nan)
print(N2.groupby(N2.date.dt.date)[[c+'_hit' for c in ['A','B','C','D_arch','F_locked','MKT']]].agg(['sum','count']).to_string())
# Nov 30 sanity: reconstructed vs dashboard A-D
gr=pd.read_csv(P+'analysis_2026-12-06/graded.csv').dropna(subset=['A']).rename(columns={'D':'D_arch'}).merge(b,left_on='game_id',right_on='gameId',suffixes=('_dash',''))
print('\nNov 30 dashboard vs reconstructed max abs diff', {k:round((gr[k+'_dash']-gr[k]).abs().max(),4) for k in ['A','B','C','D_arch']})
