"""Apply FROZEN v9.0 (model_f90_registry.json) on top of a v8.9 forecast log. Reads only; writes a new file.
Usage: python -I model_f90_daily.py <forecast_log_v8_9_DATE[_r1300].csv> <official results csv (games before DATE)> <out forecast_log_v9_0_...csv> [cache_dir]
Downloads (public): moneypuck seasonSummary skaters 2024/2025/2026 and api-web.nhle.com boxscore of each team's previous game."""
import os as _os
def _repo():
    d = _os.path.dirname(_os.path.abspath(__file__))
    while not (_os.path.isdir(_os.path.join(d, 'models')) and (_os.path.isdir(_os.path.join(d, 'site')) or _os.path.isdir(_os.path.join(d, 'dashboard_v8_8')))) and _os.path.dirname(d) != d: d = _os.path.dirname(d)
    return d
_R = _os.environ.get('NHL_REPO', _repo()) + '/'  # repo root (was /mnt/project-files/)
_W = _os.environ.get('NHL_WORK', '/tmp' if _R.startswith('/mnt/project-files') else _os.path.join(_R, 'data', 'work')) + '/'  # working data (/tmp/ in the Claude workspace)
import sys, os, json, math, subprocess, datetime as dt, pandas as pd, numpy as np
f89, official, out = sys.argv[1:4]; cache = sys.argv[4] if len(sys.argv) > 4 else _W+'v90cache'
os.makedirs(cache, exist_ok=True); assert not os.path.exists(out), 'refusing to overwrite ' + out
R = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'model_f90_registry.json')))
def get(url, fn, fresh=False):
    p = os.path.join(cache, fn)
    if fresh or not os.path.exists(p):
        import urllib.request
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=120) as r: b = r.read()
        open(p, 'wb').write(b)
    return p
# player ratings
W = dict(zip([2026, 2025, 2024], R['lineup_rating']['weights'])); K = R['lineup_rating']['shrink_games']
gs = n = None
for s, w in W.items():
    x = pd.read_csv(get(f'https://moneypuck.com/moneypuck/playerData/seasonSummary/{s}/regular/skaters.csv', f'sk{s}.csv', fresh=(s == 2026)))
    x = x[x.situation == 'all'].groupby('playerId')[['gameScore', 'games_played']].sum() * w
    gs = x.gameScore if gs is None else gs.add(x.gameScore, fill_value=0); n = x.games_played if n is None else n.add(x.games_played, fill_value=0)
val = gs / (n + K)   # replacement level 0 -> unknown players count 0
F = pd.read_csv(f89, dtype={'game_id': str}); day = F.game_date_et.iloc[0]
o = pd.read_csv(official, dtype={'game_id': str}); o = o[o.game_date_et < day]
def lineup(team):
    g = o[(o.home == team) | (o.away == team)].sort_values('game_date_et').iloc[-1]
    b = json.load(open(get(f'https://api-web.nhle.com/v1/gamecenter/{g.game_id}/boxscore', f'box_{g.game_id}.json')))
    side = 'homeTeam' if g.home == team else 'awayTeam'; ps = b['playerByGameStats'][side]
    ids = [p['playerId'] for k in ('forwards', 'defense') for p in ps[k] if p.get('toi', '00:00') != '00:00']
    return float(sum(val.get(i, 0.0) for i in ids)), len(ids), g.game_id
rows = []; now = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
for r in F.itertuples():
    lh, nh, gh = lineup(r.home); la, na, ga = lineup(r.away); diff = lh - la
    z = R['intercept'] + R['coef_logit_f89'] * math.log(r.F89_home / (1 - r.F89_home)) + R['coef_lineup'] * diff
    rows.append(dict(game_id=r.game_id, game_date_et=day, away=r.away, home=r.home, start_utc=r.start_utc, forecast_timestamp_utc=now,
        model_version='v9.0-F (v8.9 + lineup talent, frozen 2026-12-13)', F90_home=round(1 / (1 + math.exp(-z)), 4), F89_home=r.F89_home,
        lineup_talent_home=round(lh, 3), lineup_talent_away=round(la, 3), lineup_talent_diff=round(diff, 3),
        home_lineup_from_game=gh, away_lineup_from_game=ga, home_skaters=nh, away_skaters=na, v89_source=os.path.basename(f89),
        lock_status='locked_prospective', result_home_win=''))
D = pd.DataFrame(rows); D.to_csv(out, index=False)
print(D[['away', 'home', 'F89_home', 'F90_home', 'lineup_talent_away', 'lineup_talent_home', 'lineup_talent_diff']].to_string(index=False))
