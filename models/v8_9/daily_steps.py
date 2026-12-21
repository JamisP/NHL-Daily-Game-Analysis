"""Daily helper used by the 9 AM run (Dec 11 on). Inputs must already be downloaded:
  /tmp/nhlapi/score_<yday>.json, cs_<HOME>.json for each of yesterday's home teams, ts.txt (retrieval UTC)
  /tmp/nhlapi/score_<today>.json, a Daily Faceoff page saved via curl
Usage:
  python -I daily_steps.py results <yday YYYY-MM-DD> <prev official csv> <new official csv>
  python -I daily_steps.py grade <yday> <official csv>
  python -I daily_steps.py slate <today> <dailyfaceoff html> <read_utc e.g. 2026-12-11T13:43Z> <out slate json>
Never edits existing files except appending to results logs (skips game_ids already graded)."""
import os as _os
def _repo():
    d = _os.path.dirname(_os.path.abspath(__file__))
    while not (_os.path.isdir(_os.path.join(d, 'models')) and (_os.path.isdir(_os.path.join(d, 'site')) or _os.path.isdir(_os.path.join(d, 'dashboard_v8_8')))) and _os.path.dirname(d) != d: d = _os.path.dirname(d)
    return d
_R = _os.environ.get('NHL_REPO', _repo()) + '/'  # repo root (was /mnt/project-files/)
_W = _os.environ.get('NHL_WORK', '/tmp' if _R.startswith('/mnt/project-files') else _os.path.join(_R, 'data', 'work')) + '/'  # working data (/tmp/ in the Claude workspace)
import sys, json, csv, re, os
import pandas as pd
P = _R+''
cmd = sys.argv[1]
AB = {'Anaheim Ducks':'ANA','Boston Bruins':'BOS','Buffalo Sabres':'BUF','Calgary Flames':'CGY','Carolina Hurricanes':'CAR',
 'Chicago Blackhawks':'CHI','Colorado Avalanche':'COL','Columbus Blue Jackets':'CBJ','Dallas Stars':'DAL','Detroit Red Wings':'DET',
 'Edmonton Oilers':'EDM','Florida Panthers':'FLA','Los Angeles Kings':'LAK','Minnesota Wild':'MIN','Montreal Canadiens':'MTL',
 'Montréal Canadiens':'MTL','Nashville Predators':'NSH','New Jersey Devils':'NJD','New York Islanders':'NYI','New York Rangers':'NYR',
 'Ottawa Senators':'OTT','Philadelphia Flyers':'PHI','Pittsburgh Penguins':'PIT','San Jose Sharks':'SJS','Seattle Kraken':'SEA',
 'St Louis Blues':'STL','St. Louis Blues':'STL','Tampa Bay Lightning':'TBL','Toronto Maple Leafs':'TOR','Utah Mammoth':'UTA',
 'Vancouver Canucks':'VAN','Vegas Golden Knights':'VGK','Washington Capitals':'WSH','Winnipeg Jets':'WPG'}
tag = lambda d: d[5:7] + d[8:10]

if cmd == 'results':
    day, prev, out = sys.argv[2:5]
    assert not os.path.exists(out), 'refusing to overwrite ' + out
    ts = open(_W+'nhlapi/ts.txt').read().strip()
    rows = list(csv.DictReader(open(prev))); have = {r['game_id'] for r in rows}; new = []
    for r in rows:  # recheck earlier pending games is reported, not edited, here
        if 'pending' in r['verification']: print('still pending:', r['game_id'])
    for g in json.load(open(_W+f'nhlapi/score_{tag(day)}.json'))['games']:
        gid = str(g['id']); h = g['homeTeam']['abbrev']; a = g['awayTeam']['abbrev']
        if gid in have: continue
        if g['gameState'] not in ('OFF', 'FINAL'):
            print('not final, skipped:', gid, a, h, g['gameState']); continue
        f = {str(x['id']): x for x in json.load(open(_W+f'nhlapi/cs_{h}.json'))['games']}.get(gid)
        ok = bool(f) and f['gameState'] in ('OFF', 'FINAL') and f['homeTeam']['score'] == g['homeTeam']['score'] and f['awayTeam']['score'] == g['awayTeam']['score']
        hs, as_ = g['homeTeam']['score'], g['awayTeam']['score']
        new.append(dict(game_id=gid, game_date_et=day, away=a, home=h, away_score=as_, home_score=hs,
            last_period_type=g['gameOutcome']['lastPeriodType'], home_win=int(hs > as_),
            source=f'api-web.nhle.com score {day} + {h} team feed', retrieved_utc=ts,
            verification='two official sources' if ok else 'second source pending', in_moneypuck_raw_logs=True, note=''))
        print(gid, a, as_, h, hs, 'ok' if ok else 'PENDING')
    w = csv.DictWriter(open(out, 'w', newline=''), fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows + new)
    print('rows', len(rows + new))

elif cmd == 'grade':
    day, offf = sys.argv[2:4]
    ts = open(_W+'nhlapi/ts.txt').read().strip()
    off = pd.read_csv(offf); off = off[(off.game_date_et == day) & (off.verification == 'two official sources')].set_index('game_id')
    fc8 = P + f'models/v8_8/forecast_log_v8_8_{day}.csv'; f = pd.read_csv(fc8).set_index('game_id')
    rl = P + 'models/v8_8/results_log_v8_8.csv'; done = set(pd.read_csv(rl).game_id); rows = []
    for gid, o in off.iterrows():
        if gid in done or gid not in f.index: continue
        r = f.loc[gid]
        rows.append([gid, o.game_date_et, o.away, o.home, o.away_score, o.home_score, o.last_period_type, o.home_win,
                     r.F_team_home, r.F_starter_scenario_home, '', '', '', '', o.source + ' [9 AM lock graded]', ts])
    with open(rl, 'a', newline='') as fh: csv.writer(fh).writerows(rows)
    f9 = pd.read_csv(P + f'models/v8_9/forecast_log_v8_9_{day}.csv').set_index('game_id')
    rl9 = P + 'models/v8_9/results_log_v8_9.csv'; done9 = set(pd.read_csv(rl9).game_id); rows9 = []
    for gid, o in off.iterrows():
        if gid in done9 or gid not in f9.index: continue
        rows9.append([gid, o.game_date_et, o.away, o.home, o.home_win, f9.loc[gid].F89_home, ts])
    with open(rl9, 'a', newline='') as fh: csv.writer(fh).writerows(rows9)
    r = pd.read_csv(rl); r = r[r.F_team.notna()]; d = r[r.game_date_et == day]
    print('graded', len(rows), len(rows9), '| F day', ((d.F_team > .5) == d.home_win).sum(), '-', ((d.F_team > .5) != d.home_win).sum(),
          '| F total', ((r.F_team > .5) == r.home_win).sum(), '-', ((r.F_team > .5) != r.home_win).sum())
    r9 = pd.read_csv(rl9); print('F89 total', ((r9.F89 > .5) == r9.home_win).sum(), '-', ((r9.F89 > .5) != r9.home_win).sum())

elif cmd == 'slate':
    day, dfh, read_utc, out = sys.argv[2:6]
    s = open(dfh).read()
    pp = json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', s, re.S).group(1))['props']['pageProps']
    G = {}
    for g in pp['data']:
        assert g['date'] == day, ('Daily Faceoff page date', g['date'])
        G[AB[g['awayTeamName']]] = (g['awayGoalieName'], g['awayNewsStrengthName'] or 'Unconfirmed')
        G[AB[g['homeTeamName']]] = (g['homeGoalieName'], g['homeNewsStrengthName'] or 'Unconfirmed')
    sl = []
    for g in json.load(open(_W+f'nhlapi/score_{tag(day)}.json'))['games']:
        a = g['awayTeam']['abbrev']; h = g['homeTeam']['abbrev']
        ag = G.get(a, ('', 'Unavailable')); hg = G.get(h, ('', 'Unavailable'))
        sl.append(dict(id=str(g['id']), away=a, home=h, start_utc=g['startTimeUTC'], away_goalie=ag[0], away_status=ag[1],
                       home_goalie=hg[0], home_status=hg[1], goalie_read_utc=read_utc))
    json.dump(sl, open(out, 'w'), indent=0)
    n = set(pd.read_csv(_W+'nhl_raw/go/2026.csv', usecols=['name']).name) | {'Leevi Merilainen'}
    conf = sum(v[1] == 'Confirmed' for v in G.values())
    print('games', len(sl), 'confirmed', conf, 'of', len(G), '| goalies without stats history:', [v[0] for v in G.values() if v[0] not in n])
