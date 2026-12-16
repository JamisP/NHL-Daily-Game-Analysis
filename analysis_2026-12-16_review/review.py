"""Month-in-review (Nov 30 - Dec 15, 2026): models vs market, luck vs skill, surprises.
python3 -I review.py  -> prints tables, writes review_games.csv"""
import pandas as pd, numpy as np, glob, re, json
P='/mnt/project-files/'
rng=np.random.default_rng(7)
R=pd.read_csv(P+'analysis_2026-11-30/nhl_official_results_2026-27_through_2026-12-15.csv',dtype={'game_id':str})
G=pd.read_csv(P+'models/market_track/games.csv',dtype={'game_id':str})
# --- per-game MoneyPuck xG + goalies
T=pd.read_csv(P+'moneypuck_2026-27/2026-12-16_direct/all_teams_2026.csv.gz')
A=T[T.situation=='all']; A=A.assign(game_id=A.gameId.astype(str))
h=A[A.home_or_away=='HOME'][['game_id','xGoalsFor','goalsFor','scoreVenueAdjustedxGoalsFor']].rename(columns={'xGoalsFor':'xg_h','goalsFor':'g_h','scoreVenueAdjustedxGoalsFor':'sva_h'})
a=A[A.home_or_away=='AWAY'][['game_id','xGoalsFor','goalsFor','scoreVenueAdjustedxGoalsFor']].rename(columns={'xGoalsFor':'xg_a','goalsFor':'g_a','scoreVenueAdjustedxGoalsFor':'sva_a'})
X=h.merge(a,on='game_id')
GG=pd.read_csv(P+'moneypuck_2026-27/2026-12-16_direct/goalies_gbg_2026.csv.gz'); GG=GG[GG.situation=='all']
GG=GG.assign(game_id=GG.gameId.astype(str),gsax=GG.xGoals-GG.goals)
st=GG.sort_values('icetime').groupby(['game_id','home_or_away']).last().reset_index()  # starter = most ice time
gs=GG.groupby(['game_id','home_or_away']).gsax.sum().unstack().rename(columns={'HOME':'gsax_h','AWAY':'gsax_a'}).reset_index()
stn=st.pivot(index='game_id',columns='home_or_away',values='name').rename(columns={'HOME':'st_h','AWAY':'st_a'}).reset_index()
pulled=GG.groupby(['game_id','home_or_away']).size().unstack().fillna(1).gt(1).rename(columns={'HOME':'two_g_h','AWAY':'two_g_a'}).reset_index()
# projected starters (9 AM lock, v8.9 then v8.8 logs)
proj=[]
for f in sorted(glob.glob(P+'models/v8_9/forecast_log_v8_9_2026-12-??.csv'))+sorted(glob.glob(P+'models/v8_8/forecast_log_v8_8_2026-1?-??.csv')):
    d=pd.read_csv(f,dtype={'game_id':str})
    if 'away_goalie_scenario' in d: proj.append(d[['game_id','away_goalie_scenario','home_goalie_scenario','advanced_stats_through','game_date_et']])
proj=pd.concat(proj).drop_duplicates('game_id')
nm=lambda s: re.sub(r' \(.*','',str(s)).strip()
proj['pj_a']=proj.away_goalie_scenario.map(nm); proj['pj_h']=proj.home_goalie_scenario.map(nm)
proj['conf_a']=proj.away_goalie_scenario.str.contains('Confirmed'); proj['conf_h']=proj.home_goalie_scenario.str.contains('Confirmed')
proj['stats_lag_days']=(pd.to_datetime(proj.game_date_et)-pd.to_datetime(proj.advanced_stats_through)).dt.days
D=R.merge(X,on='game_id',how='left').merge(gs,on='game_id',how='left').merge(stn,on='game_id',how='left').merge(pulled,on='game_id',how='left').merge(proj[['game_id','pj_a','pj_h','conf_a','conf_h','stats_lag_days']],on='game_id',how='left')
lastname=lambda s: str(s).split()[-1].lower()
D['miss_a']=[lastname(x)!=lastname(y) if isinstance(x,str) and isinstance(y,str) else np.nan for x,y in zip(D.pj_a,D.st_a)]
D['miss_h']=[lastname(x)!=lastname(y) if isinstance(x,str) and isinstance(y,str) else np.nan for x,y in zip(D.pj_h,D.st_h)]
W=G.pivot_table(index='game_id',columns='model',values='p').reset_index(); W.columns=['game_id','p88','p89','p90']
M=G.drop_duplicates('game_id')[['game_id','mkt']]
D=D.merge(W,on='game_id',how='left').merge(M,on='game_id',how='left')
D=D[D.game_date_et>='2026-11-30'].copy()
D['xg_winner_home']=(D.xg_h>D.xg_a).astype(int)
D['ot']=D.last_period_type.isin(['OT','SO'])
D.to_csv(P+'analysis_2026-12-16_review/review_games.csv',index=False)
y=D.home_win
def br(p,y): return ((p-y)**2).mean()
def boot(d,c1,c2,n=4000):
    e=((d[c1]-d.home_win)**2-(d[c2]-d.home_win)**2).values; b=[rng.choice(e,len(e)).mean() for _ in range(n)]
    return e.mean(),np.percentile(b,2.5),np.percentile(b,97.5)
print('Games Nov30-Dec15:',len(D),' with odds:',D.mkt.notna().sum())
print('\n== 1. Same-games head-to-head ==')
for lab,cols in [('Dec 8-15 (v8.8, v8.9, mkt)',['p88','p89','mkt']),('Dec 13-15 (all three + mkt)',['p88','p89','p90','mkt']),('Nov30-Dec15 (v8.8, mkt)',['p88','mkt'])]:
    d=D.dropna(subset=cols); print(f'{lab}: n={len(d)}  '+'  '.join(f'{c} Brier {br(d[c],d.home_win):.4f} picks {((d[c]>.5)==d.home_win).mean():.3f}' for c in cols))
    for c in cols:
        if c!='mkt': m,l,u=boot(d,c,'mkt'); print(f'    {c}-mkt {m:+.4f} [{l:+.4f},{u:+.4f}]')
d=D.dropna(subset=['p88','p89']); m,l,u=boot(d,'p89','p88'); print(f'  v8.9 minus v8.8 same {len(d)} games: {m:+.4f} [{l:+.4f},{u:+.4f}]')
print('\n== 2. Luck: was the month normal? ==')
for c in ['p88','p89','mkt']:
    d=D.dropna(subset=[c]); p=d[c]; pf=np.maximum(p,1-p); fw=((p>.5)==d.home_win)
    exp_b=(p*(1-p)).mean(); sd=np.sqrt(((p*(1-p))*(1-2*p)**2).sum())/len(d)  # approx sd of Brier under own probs
    sims=[((p-(rng.random(len(p))<p))**2).mean() for _ in range(4000)]
    print(f'{c}: n={len(d)} fav expected wins {pf.sum():.1f} actual {fw.sum()}  | Brier actual {br(p,d.home_win):.4f} vs expected-if-model-is-right {np.mean(sims):.4f} (90% band {np.percentile(sims,5):.4f}-{np.percentile(sims,95):.4f})')
d=D.dropna(subset=['xg_h'])
print(f'\nxG winner won {((d.xg_h>d.xg_a)==d.home_win).mean():.3f} of {len(d)} games; xG loser won {((d.xg_h<d.xg_a)==d.home_win).sum()}')
print(f'OT/SO games: {d.ot.sum()} of {len(d)} ({d.ot.mean():.3f})')
for c in ['p88','p89','mkt']:
    e=d.dropna(subset=[c]); right=(e[c]>.5)==e.home_win; xgright=(e[c]>.5)==(e.xg_h>e.xg_a)
    print(f'{c}: picks right {right.mean():.3f} | pick out-chanced opponent {xgright.mean():.3f} | right in regulation {right[~e.ot].mean():.3f} (n={(~e.ot).sum()}) vs OT/SO {right[e.ot].mean():.3f} (n={e.ot.sum()})')
    lost_but_outchanced=((~right)&xgright).sum(); won_but_outchanced=(right&~xgright).sum()
    print(f'     model pick lost despite winning xG: {lost_but_outchanced}; pick won despite losing xG: {won_but_outchanced}')
# goalie swing
d['gsax_diff']=d.gsax_h-d.gsax_a
flip=((d.xg_h>d.xg_a)!=d.home_win)
print(f'\nxG-loser wins: {flip.sum()}; of those, the winner\'s goalie out-saved the other by 1.5+ goals in {((d.gsax_diff.abs()>1.5)&flip).sum()}')
e=d.dropna(subset=['p89']); fav_home=e.p89>.5; fav_gsax=np.where(fav_home,e.gsax_h,e.gsax_a); dog_gsax=np.where(fav_home,e.gsax_a,e.gsax_h)
print(f'v8.9 favourites goalie GSAx/game {fav_gsax.mean():+.2f}, underdogs {dog_gsax.mean():+.2f} (Dec 8-15)')
e=d.dropna(subset=['p88'])
for lab,s in [('Nov30-Dec7',e.game_date_et<'2026-12-08'),('Dec8-15',e.game_date_et>='2026-12-08')]:
    x=e[s]; fh=x.p88>.5; fg=np.where(fh,x.gsax_h,x.gsax_a); dg=np.where(fh,x.gsax_a,x.gsax_h)
    print(f'  v8.8 {lab}: n={len(x)} fav GSAx {fg.mean():+.2f}  dog GSAx {dg.mean():+.2f}  fav win {((x.p88>.5)==x.home_win).mean():.3f}  mkt Brier {br(x.mkt.dropna(),x.loc[x.mkt.notna(),"home_win"]):.4f}')
print('\n== 3. Surprises ==')
m=pd.concat([D.miss_a,D.miss_h]).dropna(); print(f'Projected 9 AM starter wrong: {int(m.sum())} of {len(m)} team-games ({m.mean():.3f})')
cf=np.r_[D.conf_a[D.miss_a.notna()].astype(bool).values,D.conf_h[D.miss_h.notna()].astype(bool).values]; mm=np.r_[D.miss_a.dropna().astype(bool).values,D.miss_h.dropna().astype(bool).values]
print(f'   wrong when Confirmed at 9AM: {mm[cf].sum()}/{cf.sum()}; when unconfirmed: {mm[~cf].sum()}/{(~cf).sum()}')
x=D[(D.miss_a==True)|(D.miss_h==True)][['game_date_et','away','home','pj_a','st_a','pj_h','st_h','home_win','p89','mkt']]; print(x.to_string(index=False))
print(f'Goalie pulled/relieved games: {(D.two_g_a.fillna(False)|D.two_g_h.fillna(False)).sum()}')
print('Stats lag (days between game and advanced_stats_through):'); print(D.stats_lag_days.value_counts().sort_index().to_string())
print('\nBiggest upsets (market fav >= 65% lost):')
u=D[(np.maximum(D.mkt,1-D.mkt)>=.65)&((D.mkt>.5)!=D.home_win)]
print(u[['game_date_et','away','home','away_score','home_score','last_period_type','mkt','p89','xg_a','xg_h','gsax_a','gsax_h']].round(2).to_string(index=False))
print(f'\nHome win rate Nov30-Dec15: {D.home_win.mean():.3f} (n={len(D)}); season to date: {R.home_win.mean():.3f} (n={len(R)})')
