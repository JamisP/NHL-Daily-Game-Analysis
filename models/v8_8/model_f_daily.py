"""Apply the FROZEN v8.8 Model F (coefficients from model_f_registry.json, no refit) to a new slate."""
import os as _os
def _repo():
    d = _os.path.dirname(_os.path.abspath(__file__))
    while not (_os.path.isdir(_os.path.join(d, 'models')) and (_os.path.isdir(_os.path.join(d, 'site')) or _os.path.isdir(_os.path.join(d, 'dashboard_v8_8')))) and _os.path.dirname(d) != d: d = _os.path.dirname(d)
    return d
_R = _os.environ.get('NHL_REPO', _repo()) + '/'  # repo root (was /mnt/project-files/)
_W = _os.environ.get('NHL_WORK', '/tmp' if _R.startswith('/mnt/project-files') else _os.path.join(_R, 'data', 'work')) + '/'  # working data (/tmp/ in the Claude workspace)
import sys, json, ast, re, math, datetime as dt
import pandas as pd, numpy as np
cities_src, official_csv, registry, slate_json, out_csv, today_s = sys.argv[1:7]
CITIES=ast.literal_eval(re.search(r"CITIES=(\{.*?\})\n",open(cities_src).read()).group(1))
R=json.load(open(registry)); models=R['models']
T=pd.read_csv(_W+'nhl_hist/team_table.csv.gz',parse_dates=['date'])
gl=pd.read_csv(_W+'nhl_hist/all_goalie.csv.gz'); gl['gsax']=gl.xGoals-gl.goals
names=pd.read_csv(_W+'nhl_raw/go/2026.csv',usecols=['playerId','name','playerTeam']).drop_duplicates()
ALIAS={'Leevi Merilainen':'Leevi Merilinen'}
off=pd.read_csv(official_csv,parse_dates=['game_date_et']); today=pd.Timestamp(today_s)
slate=json.load(open(slate_json))
BASE=['xg5_share','xg5_share_l5','xgd_pg','gd_pg','pp_xg_pg','pk_xga_pg','special_teams_net','fo_share','team_gsax_pg','rest','b2b','games_7d','travel_km','tz']
def km(a,b):
    A,B=CITIES[a],CITIES[b];P,Q=map(math.radians,[A[0],B[0]]);dl=math.radians(B[1]-A[1]);x=math.sin((Q-P)/2)**2+math.cos(P)*math.cos(Q)*math.sin(dl/2)**2
    return 6371*2*math.asin(min(1,math.sqrt(x)))
def team_feats(team,venue):
    r=T[(T.playerTeam==team)&(T.season==2026)].sort_values('date'); n=len(r); cum=lambda c:r[c].sum(); f={}
    f['xg5_share']=cum('I_F_xGoals_5on5')/(cum('I_F_xGoals_5on5')+cum('xga5'))
    l5=r.tail(5); f['xg5_share_l5']=l5.I_F_xGoals_5on5.sum()/(l5.I_F_xGoals_5on5.sum()+l5.xga5.sum())
    f['xgd_pg']=(cum('I_F_xGoals_all')-cum('xgaall'))/n; f['gd_pg']=(cum('I_F_goals_all')-cum('ga'))/n
    f['pp_xg_pg']=cum('I_F_xGoals_5on4')/n; f['pk_xga_pg']=cum('pkxga')/n; f['special_teams_net']=f['pp_xg_pg']-f['pk_xga_pg']
    f['fo_share']=cum('I_F_faceOffsWon_all')/(cum('I_F_faceOffsWon_all')+cum('fol')); f['team_gsax_pg']=cum('tgsax')/n
    o=off[(off.away==team)|(off.home==team)].sort_values('game_date_et'); lg=o.iloc[-1]
    f['rest']=min((today-lg.game_date_et).days-1,4); f['b2b']=float(f['rest']==0); f['games_7d']=int((o.game_date_et>today-pd.Timedelta(days=7)).sum())
    f['travel_km']=km(lg.home,venue); f['tz']=abs(CITIES[lg.home][2]-CITIES[venue][2])
    f['_through']=str(r.date.max().date()); f['_n']=n; return f
def g60(name):
    m=names[names.name==ALIAS.get(name,name)]
    if m.empty: return np.nan
    s=gl[gl.playerId==m.playerId.iloc[0]]; return s.gsax.sum()/(s.icetime.sum()/60+600)*60
def predict(M,X):
    x=np.array([X[c] if np.isfinite(X[c]) else mu for c,mu in zip(M['features'],M['mean'])])
    z=((x-np.array(M['mean']))/np.array(M['scale']))@np.array(M['coef'])+M['intercept']; return float(1/(1+np.exp(-z)))
now=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'); rows=[]
for g in slate:
    a,h=g['away'],g['home']; fa,fh=team_feats(a,h),team_feats(h,h)
    X={k+'_d':fh[k]-fa[k] for k in BASE}; X['starter_gsax60_d']=g60(g['home_goalie'])-g60(g['away_goalie'])
    rows.append(dict(game_id=g['id'],game_date_et=today_s,away=a,home=h,start_utc=g['start_utc'],forecast_timestamp_utc=now,model_version='v8.8-F (frozen 2026-11-30 coefficients)',
      F_team_home=round(predict(models['F_team'],X),4),F_starter_scenario_home=round(predict(models['F_starter'],X),4),
      away_goalie_scenario=f"{g['away_goalie']} ({g['away_status']} per Daily Faceoff, read {g['goalie_read_utc']})",home_goalie_scenario=f"{g['home_goalie']} ({g['home_status']} per Daily Faceoff, read {g['goalie_read_utc']})",
      advanced_stats_through=min(fa['_through'],fh['_through']),away_stats_games=fa['_n'],home_stats_games=fh['_n'],away_rest=fa['rest'],home_rest=fh['rest'],
      away_travel_km=round(fa['travel_km']),home_travel_km=round(fh['travel_km']),lock_status='locked_prospective',result_home_win=''))
pd.DataFrame(rows).to_csv(out_csv,index=False); print(pd.DataFrame(rows)[['away','home','F_team_home','F_starter_scenario_home','away_rest','home_rest','away_travel_km','home_travel_km']])
