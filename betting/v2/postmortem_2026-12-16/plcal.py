import pandas as pd,numpy as np,json,glob
PM=json.load(open('/mnt/project-files/models/v8_9/puckline_map.json'))
lg=lambda p: np.log(p/(1-p)); sg=lambda x:1/(1+np.exp(-x))
R=pd.read_csv('/mnt/project-files/analysis_2026-11-30/nhl_official_results_2026-27_through_2026-12-15.csv',dtype={'game_id':str})
R['margin']=R.home_score-R.away_score
G=pd.read_csv('/mnt/project-files/models/market_track/games.csv',dtype={'game_id':str})
# market spreads: last pull before start, no-vig home -1.5 & away -1.5 where available
rows=[]
for f in sorted(glob.glob('/mnt/project-files/odds/v1/output/nhl_odds_raw_*.csv')):
    o=pd.read_csv(f); o=o[(o.market=='spreads')&(o.line.abs()==1.5)&o.book.isin(['fanduel','draftkings'])]
    o=o[pd.to_datetime(o.retrieved_utc,utc=True)<pd.to_datetime(o.start_utc,utc=True)]
    rows.append(o)
O=pd.concat(rows); O['dec']=O.american_price.apply(lambda a:1+a/100 if a>0 else 1+100/abs(a)); O['imp']=1/O.dec
O['is_home']=O.side==O.home; O['home_line']=np.where(O.is_home,O.line,-O.line)
O=O.sort_values('retrieved_utc').groupby(['start_utc','home_abbr','away_abbr','book','home_line','is_home']).last().reset_index()
pv=O.pivot_table(index=['start_utc','home_abbr','away_abbr','book','home_line'],columns='is_home',values='imp').dropna().reset_index()
pv['p_home_side']=pv[True]/(pv[True]+pv[False])
M=pv.groupby(['start_utc','home_abbr','away_abbr','home_line']).p_home_side.mean().reset_index()
M['date']=pd.to_datetime(M.start_utc,utc=True).dt.tz_convert('America/New_York').dt.strftime('%Y-%m-%d')
out=[]
for model in G.model.unique():
    g=G[G.model==model].merge(R[['game_id','margin']],on='game_id')
    for r in g.itertuples():
        p=r.p; fav_home=p>=.5
        pc=sg(PM['home_by2']['a']+PM['home_by2']['b']*lg(p)) if fav_home else sg(PM['away_by2']['a']+PM['away_by2']['b']*lg(p))
        cov=(r.margin>=2) if fav_home else (r.margin<=-2)
        mm=M[(M.date==r.game_date_et)&(M.home_abbr==r.home)&(M.away_abbr==r.away)]
        mk=np.nan
        if fav_home:
            x=mm[mm.home_line==-1.5]; mk=x.p_home_side.iloc[0] if len(x) else np.nan
        else:
            x=mm[mm.home_line==1.5]; mk=1-x.p_home_side.iloc[0] if len(x) else np.nan
        out.append(dict(model=model,game_id=r.game_id,p_fav=max(p,1-p),fav_home=fav_home,map_cover=pc,mkt_cover=mk,covered=int(cov),fav_won=int((r.margin>0)==fav_home)))
D=pd.DataFrame(out); D.to_csv('/tmp/plcal.csv',index=False)
for m,d in D.groupby('model'):
    dm=d.dropna(subset=['mkt_cover'])
    print(f"\n{m}: n={len(d)}  model fav win avg {d.p_fav.mean():.3f} actual {d.fav_won.mean():.3f} | map cover avg {d.map_cover.mean():.3f} actual cover {d.covered.mean():.3f}")
    print(f"  with market spread (n={len(dm)}): map {dm.map_cover.mean():.3f}  market {dm.mkt_cover.mean():.3f}  actual {dm.covered.mean():.3f}")
    print(f"  Brier cover: map {((dm.map_cover-dm.covered)**2).mean():.4f}  market {((dm.mkt_cover-dm.covered)**2).mean():.4f}")
    d['bin']=pd.cut(d.p_fav,[.5,.55,.6,.65,1])
    print(d.groupby('bin',observed=True).agg(n=('covered','size'),p_fav=('p_fav','mean'),won=('fav_won','mean'),map=('map_cover','mean'),mkt=('mkt_cover','mean'),covered=('covered','mean')).round(3).to_string())
