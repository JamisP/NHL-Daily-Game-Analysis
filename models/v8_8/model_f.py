"""v8.8 challenger Model F: regularized logistic regression on pre-game factor differences (home minus away).
Inputs: games_features + team_table from factors_hist.py, official results CSV, goalie table, v0_2 CITIES."""
import sys, json, ast, re, math, hashlib, datetime as dt
import pandas as pd, numpy as np
from sklearn.linear_model import LogisticRegression
cities_src, official_csv, holdout_csv, outdir = sys.argv[1:5]
CITIES=ast.literal_eval(re.search(r"CITIES=(\{.*?\})\n",open(cities_src).read()).group(1))
G=pd.read_csv('/tmp/nhl_hist/games_features.csv.gz',parse_dates=['date'])
T=pd.read_csv('/tmp/nhl_hist/team_table.csv.gz',parse_dates=['date'])
gl=pd.read_csv('/tmp/nhl_hist/all_goalie.csv.gz'); gl['gsax']=gl.xGoals-gl.goals
BASE=['xg5_share','xg5_share_l5','xgd_pg','gd_pg','pp_xg_pg','pk_xga_pg','special_teams_net','fo_share','team_gsax_pg','rest','b2b','games_7d','travel_km','tz']
VARIANTS={'F_team':BASE,'F_starter':BASE+['starter_gsax60']}
C=0.1
def fit(train,feats):
    cols=[f+'_d' for f in feats]; tr=train.dropna(subset=cols)
    X=tr[cols].values; mu=X.mean(0); sd=X.std(0)+1e-9
    m=LogisticRegression(C=C).fit((X-mu)/sd,tr.y)
    return dict(features=cols,mean=mu.tolist(),scale=sd.tolist(),coef=m.coef_[0].tolist(),intercept=float(m.intercept_[0]),n_train=int(len(tr)),
                train_seasons=[int(tr.season.min()),int(tr.season.max())],train_last_date=str(tr.date.max().date()))
def predict(M,X):
    X=X[M['features']].astype(float).copy()
    for c,mu in zip(M['features'],M['mean']): X[c]=X[c].fillna(mu)
    z=((X.values-np.array(M['mean']))/np.array(M['scale']))@np.array(M['coef'])+M['intercept']
    return 1/(1+np.exp(-z))
def scores(p,y):
    p=np.clip(p,1e-6,1-1e-6); return dict(n=int(len(y)),correct=int(((p>.5)==y).sum()),brier=round(float(((p-y)**2).mean()),6),log_loss=round(float(-(y*np.log(p)+(1-y)*np.log(1-p)).mean()),6))
out={}
# 1) same-sample comparison vs A-D: train strictly before 2026-11-13, test on holdout games we have features for
H=pd.read_csv(holdout_csv); cut=pd.Timestamp('2026-11-13')
hx=G[G.index.isin([])]  # placeholder
Gi=G.set_index('gameId'); hh=H[H.id.isin(Gi.index)].copy()
cmp={}
for v,f in VARIANTS.items():
    M=fit(G[G.date<cut],f); hh[v]=predict(M,Gi.loc[hh.id].reset_index())
for m in ['A','B','C','D','F_team','F_starter']: cmp[m]=scores(hh[m].values,hh.y.values)
cmp['coin_flip']=scores(np.full(len(hh),.5),hh.y.values)
out['same_sample_holdout']=dict(games=int(len(hh)),dates=[hh.date.min(),hh.date.max()],note='A-D probabilities from 01_latest/backtest_holdout.csv; F trained only on games before 2026-11-13. Holdout games after 2026-11-24 lack MoneyPuck advanced logs and are excluded.',scores=cmp)
# 2) final fit on all labelled games before today
today=pd.Timestamp('2026-11-30')
models={v:fit(G[G.date<today],f) for v,f in VARIANTS.items()}
# 3) tonight's features
off=pd.read_csv(official_csv,parse_dates=['game_date_et'])
slate=[('2026020431','CAR','NYR','2026-12-01T00:00:00Z'),('2026020432','CBJ','PIT','2026-12-01T00:00:00Z'),('2026020433','PHI','TOR','2026-12-01T00:30:00Z'),('2026020434','CHI','WPG','2026-12-01T00:30:00Z'),('2026020435','MTL','UTA','2026-12-01T02:30:00Z')]
snapshot_goalies={'CAR':('Brandon Bussi','Likely'),'NYR':('Joonas Korpisalo','Confirmed'),'CBJ':('Cam Talbot','Confirmed'),'PIT':('Sergei Murashov','Confirmed'),'PHI':('Dan Vladar','Confirmed'),'TOR':('Anthony Stolarz','Likely'),'CHI':('Drew Commesso','Unconfirmed'),'WPG':('Stuart Skinner','Likely'),'MTL':('Jacob Fowler','Confirmed'),'UTA':('Karel Vejmelka','Likely')}
names=pd.read_csv('/tmp/nhl_raw/go/2026.csv',usecols=['playerId','name']).drop_duplicates()
def km(a,b):
    A,B=CITIES[a],CITIES[b];P,Q=map(math.radians,[A[0],B[0]]);dl=math.radians(B[1]-A[1]);x=math.sin((Q-P)/2)**2+math.cos(P)*math.cos(Q)*math.sin(dl/2)**2
    return 6371*2*math.asin(min(1,math.sqrt(x)))
def team_feats(team,venue):
    r=T[(T.playerTeam==team)&(T.season==2026)].sort_values('date')
    last=r.iloc[-1]; n=len(r)
    cum=lambda c: r[c].sum()
    f={}
    f['xg5_share']=cum('I_F_xGoals_5on5')/(cum('I_F_xGoals_5on5')+cum('xga5'))
    l5=r.tail(5); f['xg5_share_l5']=l5.I_F_xGoals_5on5.sum()/(l5.I_F_xGoals_5on5.sum()+l5.xga5.sum())
    f['xgd_pg']=(cum('I_F_xGoals_all')-cum('xgaall'))/n; f['gd_pg']=(cum('I_F_goals_all')-cum('ga'))/n
    f['pp_xg_pg']=cum('I_F_xGoals_5on4')/n; f['pk_xga_pg']=cum('pkxga')/n; f['special_teams_net']=f['pp_xg_pg']-f['pk_xga_pg']
    f['fo_share']=cum('I_F_faceOffsWon_all')/(cum('I_F_faceOffsWon_all')+cum('fol')); f['team_gsax_pg']=cum('tgsax')/n
    # schedule features from OFFICIAL results (current through Nov 29)
    o=off[(off.away==team)|(off.home==team)].sort_values('game_date_et'); lg=o.iloc[-1]
    f['rest']=min((today-lg.game_date_et).days-1,4); f['b2b']=float(f['rest']==0)
    f['games_7d']=int((o.game_date_et>today-pd.Timedelta(days=7)).sum())
    f['travel_km']=km(lg.home,venue); f['tz']=abs(CITIES[lg.home][2]-CITIES[venue][2])
    f['_stats_games']=n; f['_stats_through']=str(last.date.date()); f['_last_game']=str(lg.game_date_et.date())
    return f
def goalie_g60(name):
    m=names[names.name==name]
    if m.empty: return np.nan
    pid=m.playerId.iloc[0]; s=gl[gl.playerId==pid]; return s.gsax.sum()/(s.icetime.sum()/60+600)*60
now=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
rows=[]
for gid,a,h,start in slate:
    fa,fh=team_feats(a,h),team_feats(h,h)
    X={k+'_d':fh[k]-fa[k] for k in BASE}
    ga,gh=snapshot_goalies[a],snapshot_goalies[h]
    X['starter_gsax60_d']=goalie_g60(gh[0])-goalie_g60(ga[0])
    Xd=pd.DataFrame([X])
    rows.append(dict(game_id=gid,game_date_et='2026-11-30',away=a,home=h,start_utc=start,forecast_timestamp_utc=now,model_version='v8.8-F',
        F_team_home=round(float(predict(models['F_team'],Xd)[0]),4),F_starter_scenario_home=round(float(predict(models['F_starter'],Xd)[0]),4),
        away_goalie_scenario=f'{ga[0]} ({ga[1]} per 13:58 ET snapshot)',home_goalie_scenario=f'{gh[0]} ({gh[1]} per 13:58 ET snapshot)',
        advanced_stats_through=fa['_stats_through'],away_stats_games=fa['_stats_games'],home_stats_games=fh['_stats_games'],
        away_rest=fa['rest'],home_rest=fh['rest'],away_travel_km=round(fa['travel_km']),home_travel_km=round(fh['travel_km']),
        lock_status='locked_prospective',result_home_win=''))
    rows[-1]['_X']=X
F=pd.DataFrame(rows)
out['models']=models; out['C']=C; out['variants']={k:v for k,v in VARIANTS.items()}
out['created_utc']=now
out['data']=dict(train='MoneyPuck game-by-game skater+goalie logs 2008-09..2025-26 (uploaded) + 2026-27 raw logs through 2026-11-24; labels: summed skater goals (shootout ties excluded) overridden by official NHL results for 2026-27',
    hashes={p:hashlib.sha256(open(p,'rb').read()).hexdigest() for p in ['/tmp/nhl_hist/games_features.csv.gz',official_csv]},
    known_limits=['shootout games excluded from historical labels','starter_gsax60 trained on actual starters (only known pregame once confirmed)','2026-27 advanced stats stop at 2026-11-24 (games Nov 25-29 lack MoneyPuck logs)','travel uses approximate metro coordinates'])
import os; os.makedirs(outdir,exist_ok=True)
json.dump(out,open(f'{outdir}/model_f_registry.json','w'),indent=1,default=str)
F.drop(columns='_X').to_csv(f'{outdir}/forecast_log_v8_8.csv',index=False)
pd.DataFrame([r['_X'] for r in rows],index=F.game_id).to_csv(f'{outdir}/tonight_features_2026-11-30.csv')
print(json.dumps(out['same_sample_holdout'],indent=1,default=str))
print(F.drop(columns='_X').T.to_string())
for v,M in models.items(): print(v,M['n_train'],dict(zip(M['features'],np.round(M['coef'],3))),round(M['intercept'],3))
