"""Daily slate refresh: writes the dashboard's data file (data.json), never the page.
Usage: python3 -I refresh_slate.py <data.json> <date> <odds_stamp|none> <v8.8 forecast csv> <slate json> <official results csv>
Updates d.slate, d.schedule, d.stamp, d.last, d.stats_through, d.results (new official finals appended),
d.new_audit (graded locked forecasts), d.warnings and, unless odds_stamp is none, d.odds. The previous slate is
archived in d.archived_slates. Forecast and results logs are only read, never edited."""
import os as _os
def _repo():
    d = _os.path.dirname(_os.path.abspath(__file__))
    while not (_os.path.isdir(_os.path.join(d, 'models')) and (_os.path.isdir(_os.path.join(d, 'site')) or _os.path.isdir(_os.path.join(d, 'dashboard_v8_8')))) and _os.path.dirname(d) != d: d = _os.path.dirname(d)
    return d
_R = _os.environ.get('NHL_REPO', _repo()) + '/'  # repo root (was /mnt/project-files/)
_W = _os.environ.get('NHL_WORK', '/tmp' if _R.startswith('/mnt/project-files') else _os.path.join(_R, 'data', 'work')) + '/'  # working data (/tmp/ in the Claude workspace)
import sys,json,math,os,datetime as dt
import pandas as pd, numpy as np
path,date,stamp_odds,fc_csv,slate_json,off_csv=sys.argv[1:7]
d=json.load(open(path))
def clean(x):
    if isinstance(x,float) and not math.isfinite(x): return None
    if isinstance(x,dict): return {k:clean(v) for k,v in x.items()}
    if isinstance(x,list): return [clean(v) for v in x]
    return x
def save():
    tmp=path+'.tmp'; json.dump(clean(d),open(tmp,'w'),separators=(',',':'),allow_nan=False); os.replace(tmp,path)
fc=pd.read_csv(fc_csv); sl={g['id']:g for g in json.load(open(slate_json))}
names=pd.read_csv(_W+'nhl_raw/go/2026.csv',usecols=['playerId','name']).drop_duplicates()
gl=pd.read_csv(_W+'nhl_hist/all_goalie.csv.gz'); gl['gsax']=gl.xGoals-gl.goals
ALIAS={'Leevi Merilainen':'Leevi Merilinen'}
def g60(n):
    m=names[names.name==ALIAS.get(n,n)]
    if m.empty: return None
    x=gl[gl.playerId==m.playerId.iloc[0]]; return float(x.gsax.sum()/(x.icetime.sum()/60+600)*60)
et=lambda u: (pd.Timestamp(u).tz_convert('America/New_York')).strftime('%H:%M')
# archive previous slate
d.setdefault('archived_slates',{})[d['schedule']['date']]={'slate':d['slate'],'schedule':d['schedule'],'stamp':d['stamp']}
slate=[];games=[]
for _,r in fc.iterrows():
    g=sl[str(r.game_id)]; read=g['goalie_read_utc']
    gd=[{'name':g['away_goalie'],'status':g['away_status'],'stamp':read,'rate':g60(g['away_goalie']),'teamRate':None,'applied':False},{'name':g['home_goalie'],'status':g['home_status'],'stamp':read,'rate':g60(g['home_goalie']),'teamRate':None,'applied':False}]
    v={k:(None if pd.isna(x) else (x.item() if hasattr(x,'item') else x)) for k,x in r.items()}
    e=dict(away=r.away,home=r.home,time=et(r.start_utc),started=False,goalies=[[x['name'],x['status'],x['stamp']] for x in gd],A=None,B=None,C=None,D=None,F=float(r.F_team_home),Fs=float(r.F_starter_scenario_home),v88=v,goalieDetails=gd,counts=[int(r.away_stats_games),int(r.home_stats_games)])
    slate.append(e); games.append(dict(away=r.away,home=r.home,time=e['time'],started=False,goalies=e['goalies']))
now=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
d['slate']=slate; d['schedule']={'date':date,'asof':now,'source':f'https://api-web.nhle.com/v1/score/{date}','goalieSource':f'https://www.dailyfaceoff.com/starting-goalies/{date}','games':games}
d['stamp']=now; d['preferred_model']='F'
STATS_TS=pd.read_csv(_W+'nhl_hist/team_table.csv.gz',usecols=['date'],parse_dates=['date']).date.max(); STATS=STATS_TS.strftime('%b %d').replace(' 0', ' '); d['last']=STATS_TS.strftime('%Y-%m-%d'); d['stats_through']=STATS
# results: add newest official
off=pd.read_csv(off_csv)
have={r['id'] for r in d['results']}
for _,o in off[~off.game_id.isin(have)].iterrows():
    d['results'].append(dict(id=int(o.game_id),date=o.game_date_et,away=o.away,home=o.home,away_score=int(o.away_score),home_score=int(o.home_score),period=o.last_period_type,source=o.source,verification=('official_two_sources' if o.verification in ('two official sources','matched in both teams season feeds') else 'official_single_source_recheck_pending'),advanced_rows=False,home_win=int(o.home_win),winner=o.home if o.home_win else o.away,official_report_url=f"https://www.nhl.com/scores/htmlreports/20262027/GS0{str(o.game_id)[-5:]}.HTM",secondary_source=''))
# graded locked forecasts -> new_audit
rl=pd.read_csv(_R+'models/v8_8/results_log_v8_8.csv'); aud=[]
for _,r in rl.iterrows():
    for m in ['F_team','F_starter','A','B','C','D']:
        if pd.isna(r[m]): continue
        p=float(r[m]); aud.append(dict(date=r.game_date_et,away=r.away,home=r.home,model=m,p=p,y=int(r.home_win),brier=(p-r.home_win)**2))
if os.path.exists(_R+'models/v8_9/results_log_v8_9.csv'):
    for _,r in pd.read_csv(_R+'models/v8_9/results_log_v8_9.csv').iterrows():
        p=float(r.F89); aud.append(dict(date=r.game_date_et,away=r.away,home=r.home,model='F89',p=p,y=int(r.home_win),brier=(p-r.home_win)**2))
d['new_audit']=aud
d['warnings']=[f"Slate for {date}: Model F (v8.8, frozen coefficients) locked {pd.Timestamp(fc.forecast_timestamp_utc.iloc[0]).tz_convert('America/New_York').strftime('%I:%M %p').lstrip('0')} ET. A–D and player projections are unavailable for this slate (the v8.5 engine isn't in the project). Team stats run through {STATS} (MoneyPuck game logs); rest, back-to-backs and travel use official results through {pd.Timestamp(off.game_date_et.max()).strftime('%b %d').replace(' 0', ' ')}. Starters are Daily Faceoff reports, mostly unconfirmed."]
if stamp_odds=='none': d['warnings'].append(f'Odds for {date} have not been pulled yet. The odds shown are from the previous pull and do not cover this slate.')
# --- odds
if stamp_odds=='none':
    save(); print('games',len(slate),'odds skipped','results',len(d['results'])); sys.exit()
r=pd.read_csv(_R+f'odds/v1/output/nhl_odds_raw_{stamp_odds}.csv'); n=pd.read_csv(_R+f'odds/v1/output/nhl_odds_novig_{stamp_odds}.csv')
BOOKS={'fanduel':'FanDuel','draftkings':'DraftKings','betmgm':'BetMGM','espnbet':'theScore Bet','ballybet':'Bally Bet','bovada':'Bovada','betrivers':'BetRivers','hardrockbet':'Hard Rock Bet','betonlineag':'BetOnline','lowvig':'LowVig'}
order=lambda b:(0 if b=='fanduel' else 1 if b=='draftkings' else 2, BOOKS.get(b,b))
odds={'retrieved_utc':r.retrieved_utc.min(),'books':BOOKS,'games':{}}
for (a,h),g in r.groupby(['away_abbr','home_abbr']):
    G={'h2h':[],'goal':[],'shots':[]}; hh=g[g.market=='h2h']; nv=n[(n.away_abbr==a)&(n.home_abbr==h)&(n.market=='h2h')]
    if len(hh):
        home=hh.home.iloc[0]
        for b in sorted(hh.book.unique(),key=order):
            x=hh[hh.book==b]; y=nv[nv.book==b]
            if len(x)<2 or len(y)<2: continue
            G['h2h'].append(dict(book=b,away=int(x[x.side!=home].american_price.iloc[0]),home=int(x[x.side==home].american_price.iloc[0]),home_nv=float(y[y.side==home].no_vig_prob.iloc[0]),overround=float(y.overround.iloc[0]),updated=x.book_last_update_utc.iloc[0]))
    for p,x in g[g.market=='player_goal_scorer_anytime'].groupby('player'): G['goal'].append(dict(player=p,prices={b:int(v) for b,v in zip(x.book,x.american_price)}))
    ss=g[g.market=='player_shots_on_goal']; sn=n[(n.away_abbr==a)&(n.home_abbr==h)&(n.market=='player_shots_on_goal')]
    for (p,line),x in ss.groupby(['player','line']):
        rows={}
        for b,xb in x.groupby('book'):
            o=xb[xb.side=='Over'].american_price; u=xb[xb.side=='Under'].american_price; yn=sn[(sn.player==p)&(sn.line==line)&(sn.book==b)&(sn.side=='Over')].no_vig_prob
            rows[b]=dict(over=int(o.iloc[0]) if len(o) else None,under=int(u.iloc[0]) if len(u) else None,over_nv=float(yn.iloc[0]) if len(yn) else None)
        G['shots'].append(dict(player=p,line=float(line),books=rows))
    odds['games'][f'{a}-{h}']=G
d['odds']=odds
save(); print('games',len(slate),'odds games',len(odds['games']),'results',len(d['results']))
