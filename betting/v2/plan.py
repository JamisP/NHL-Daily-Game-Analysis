"""Daily $50 betting plan from Model F v8.9 (paper plan; analysis, not a guarantee).
Usage: plan.py <date YYYY-MM-DD> <forecast_v8_9.csv> <odds_raw.csv|none> [--budget 50] [--books fanduel,draftkings]
Win chance used = 50% Model F v8.9 + 50% market no-vig consensus (F has not beaten the market yet).
Moneyline: side's win chance. Puck line (if 'spreads' odds exist): cover chance from models/v8_9/puckline_map.json.
Filters: edge >= 3% (moneyline) or >= 6% (puck line, from Dec 16) at the best FanDuel/DraftKings price, price between -200 and +200, one bet per game.
Stake: quarter Kelly on a $500 notional bankroll (10 days of $50), max $15 per bet, total <= daily budget. No bet = pass.
Goalie rule (Dec 16, Jamis chose it after the month-one review): a game uses F89_home (with the starting-goalie term) only when
Daily Faceoff lists BOTH starters as Confirmed in the forecast file passed in; otherwise it uses F89_no_starter_home (goalie term neutral).
Pass the 1 PM _r1300 file when it exists so later confirmations count. --goalie-rule always restores the old behaviour.
Writes plan_<date>.json and appends rows to plan_log.csv (status 'plan')."""
import os as _os
def _repo():
    d = _os.path.dirname(_os.path.abspath(__file__))
    while not (_os.path.isdir(_os.path.join(d, 'models')) and (_os.path.isdir(_os.path.join(d, 'site')) or _os.path.isdir(_os.path.join(d, 'dashboard_v8_8')))) and _os.path.dirname(d) != d: d = _os.path.dirname(d)
    return d
_R = _os.environ.get('NHL_REPO', _repo()) + '/'  # repo root (was /mnt/project-files/)
_W = _os.environ.get('NHL_WORK', '/tmp' if _R.startswith('/mnt/project-files') else _os.path.join(_R, 'data', 'work')) + '/'  # working data (/tmp/ in the Claude workspace)
import sys, json, os, argparse, datetime as dt
import numpy as np, pandas as pd
ap=argparse.ArgumentParser(); ap.add_argument('date'); ap.add_argument('forecast'); ap.add_argument('odds')
ap.add_argument('--budget',type=float,default=50); ap.add_argument('--books',default='fanduel,draftkings')
ap.add_argument('--bankroll',type=float,default=500); ap.add_argument('--kelly',type=float,default=.25)
ap.add_argument('--max-bet',type=float,default=15); ap.add_argument('--min-edge',type=float,default=.03); ap.add_argument('--min-edge-pl',type=float,default=.06)  # Dec 16: Jamis chose a higher bar for puck lines
ap.add_argument('--goalie-rule',choices=['confirmed','always'],default='confirmed')  # Dec 16: Jamis chose 'confirmed'
ap.add_argument('--weight',type=float,default=.5); ap.add_argument('--no-log',action='store_true')
a=ap.parse_args(); HERE=os.path.dirname(os.path.abspath(__file__))
PM=json.load(open(_R+'models/v8_9/puckline_map.json'))
fc=pd.read_csv(a.forecast,dtype={'game_id':str}); now=dt.datetime.now(dt.timezone.utc)
books=a.books.split(',')
dec=lambda am: 1+am/100 if am>0 else 1+100/abs(am)
def lg(p): return np.log(p/(1-p))
def pmap(k,ph): return float(1/(1+np.exp(-(PM[k]['a']+PM[k]['b']*lg(ph)))))
cands=[]; seen=[]; goalie_used={}; odds_note='none'
if a.odds!='none' and os.path.exists(a.odds):
    raw=pd.read_csv(a.odds); odds_note=os.path.basename(a.odds); retrieved=raw.retrieved_utc.max()
    for _,g in fc.iterrows():
        o=raw[(raw.home_abbr==g.home)&(raw.away_abbr==g.away)]
        if o.empty: continue
        start=pd.Timestamp(o.start_utc.iloc[0]);
        if start<=pd.Timestamp(now): continue
        seen.append(g.game_id)
        both_conf=all('(Confirmed' in str(g[c]) for c in ['away_goalie_scenario','home_goalie_scenario'])
        use_goalie=a.goalie_rule=='always' or both_conf or 'F89_no_starter_home' not in fc
        f=float(g.F89_home) if use_goalie else float(g.F89_no_starter_home); goalie_used[g.game_id]=bool(use_goalie)
        for mk in ['h2h','spreads']:
            m=o[o.market==mk].copy()
            if m.empty: continue
            m['is_home']=m.side==m.home
            m['imp']=1/m.american_price.apply(dec)
            if mk=='spreads':
                m=m[m.line.abs()==1.5].copy(); m['home_line']=np.where(m.is_home,m.line,-m.line)
                groups=[(hl,m[m.home_line==hl]) for hl in sorted(m.home_line.unique())]
            else: groups=[(None,m)]
            for hl,mm in groups:
              # no-vig consensus: books listing both sides of this same pairing
              pv=mm.pivot_table(index='book',columns='is_home',values='imp',aggfunc='last').dropna()
              if pv.empty or True not in pv or False not in pv: continue
              mkt_home=float((pv[True]/(pv[True]+pv[False])).mean())
              for is_home in [True,False]:
                s=mm[(mm.is_home==is_home)&mm.book.isin(books)]
                if s.empty: continue
                b=s.loc[s.american_price.apply(dec).idxmax()]
                if mk=='h2h':
                    model=f if is_home else 1-f; label='Moneyline'; line=None
                else:
                    line=float(b.line)
                    if is_home: model=pmap('home_by2',f) if line<0 else 1-pmap('away_by2',f)
                    else: model=pmap('away_by2',f) if line<0 else 1-pmap('home_by2',f)
                    label=f'Puck line {line:+.1f}'
                mk_side=mkt_home if is_home else 1-mkt_home
                est=a.weight*model+(1-a.weight)*mk_side; d=dec(b.american_price); edge=est*d-1
                cands.append(dict(game_id=g.game_id,matchup=f'{g.away} @ {g.home}',start_utc=start.strftime('%Y-%m-%dT%H:%MZ'),team=g.home if is_home else g.away,
                    market=label,line=line,book=b.book,american=int(b.american_price),model_p=round(model,3),market_p=round(mk_side,3),est_p=round(est,3),
                    breakeven=round(1/d,3),edge=round(edge,3),kelly=max(edge/(d-1),0)*a.kelly))
C=pd.DataFrame(cands)
picks=pd.DataFrame()
if len(C):
    ok=C[(C.edge>=np.where(C.market.astype(str).str.startswith('Puck'),a.min_edge_pl,a.min_edge))&(C.american>=-200)&(C.american<=200)].sort_values('edge',ascending=False)
    picks=ok.drop_duplicates('game_id').copy()
    if len(picks):
        picks['stake']=np.minimum(picks.kelly*a.bankroll,a.max_bet)
        tot=picks.stake.sum()
        if tot>a.budget: picks['stake']=picks.stake*a.budget/tot
        picks['stake']=picks.stake.round(0)
        picks=picks[picks.stake>=1]
plan=dict(date=a.date,created_utc=now.strftime('%Y-%m-%dT%H:%M:%SZ'),budget=a.budget,books=books,odds_file=odds_note,
    games_with_odds=len(seen),games_total=len(fc),puckline_odds=bool(len(C) and C.market.str.startswith('Puck').any()),
    goalie_term_used={k:v for k,v in goalie_used.items()},
    settings=dict(goalie_rule=a.goalie_rule,weight_F=a.weight,min_edge=a.min_edge,min_edge_puckline=a.min_edge_pl,price_range='-200..+200',kelly=a.kelly,notional_bankroll=a.bankroll,max_bet=a.max_bet),
    picks=picks.drop(columns=['kelly']).to_dict('records') if len(picks) else [],
    considered=C.drop(columns=['kelly']).sort_values('edge',ascending=False).to_dict('records') if len(C) else [])
plan['total_stake']=float(sum(p['stake'] for p in plan['picks'])); plan['pass']=len(plan['picks'])==0
json.dump(plan,open(os.path.join('/tmp' if a.no_log else HERE,f'plan_{a.date}.json'),'w'),indent=1,default=str)  # --no-log is a dry run: never touches saved plans
if not a.no_log and plan['picks']:
    L=pd.DataFrame(plan['picks']).assign(date_et=a.date,created_utc=plan['created_utc'],odds_file=odds_note,status='plan',result='',profit='')
    f=os.path.join(HERE,'plan_log.csv'); L.to_csv(f,mode='a',header=not os.path.exists(f),index=False)
print(json.dumps({k:plan[k] for k in ['date','games_with_odds','puckline_odds','total_stake','pass']}))
print(pd.DataFrame(plan['picks']).to_string() if plan['picks'] else 'PASS')
