"""Standalone NHL daily refresh. No Claude needed. Replaces the "NHL 9 AM refresh", "NHL 1 PM goalie refresh"
and "Daily NHL odds pull" scheduled tasks.

  python refresh/run_daily.py morning   # ~9 AM ET: grade last night, refresh stats, lock today's forecasts, update site/data.json
  python refresh/run_daily.py odds      # ~12:15 PM ET: pull FanDuel/DraftKings odds (needs ODDS_API_KEY), betting plan
  python refresh/run_daily.py goalies   # ~1 PM ET: re-read starting goalies, write _r1300 revision forecasts, update site/data.json
  add --date YYYY-MM-DD to run for another day.

Integrity rules kept from the Claude runs: forecast and results logs are append-only, locked forecasts and
coefficients are never changed, dated official-results files are never overwritten, and games without a
pre-game odds pull are left out. A step that has already run today is skipped, so a re-run is safe.
"""
import os, sys, re, json, glob, shutil, argparse, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, CITIES, SEASON, SEASON_ID, OFFICIAL, w, save, get, py, today_et, utc_stamp, latest_official  # noqa: E402
import moneypuck  # noqa: E402

API = 'https://api-web.nhle.com/v1'
DF = 'https://www.dailyfaceoff.com/starting-goalies/{}'
M8, M9, M90 = (os.path.join(ROOT, 'models', v) for v in ('v8_8', 'v8_9', 'v9_0'))
ODDS_OUT = os.path.join(ROOT, 'odds', 'v1', 'output')
SITE_JSON = os.path.join(ROOT, 'site', 'data.json')
tag = lambda d: d[5:7] + d[8:10]  # noqa: E731


def nhl_api(yday, today):
    ts = utc_stamp()
    save(f'{API}/score/{yday}', w('nhlapi', f'score_{tag(yday)}.json'))
    save(f'{API}/score/{today}', w('nhlapi', f'score_{tag(today)}.json'))
    for g in json.load(open(w('nhlapi', f'score_{tag(yday)}.json')))['games']:
        h = g['homeTeam']['abbrev']
        save(f'{API}/club-schedule-season/{h}/{SEASON_ID}', w('nhlapi', f'cs_{h}.json'))
    open(w('nhlapi', 'ts.txt'), 'w').write(ts)
    return [g for g in json.load(open(w('nhlapi', f'score_{tag(today)}.json')))['games']]


def goalie_page(today):
    """Save today's Daily Faceoff starting-goalies page. Returns (path, read time UTC)."""
    read = utc_stamp()
    html = get(DF.format(today)).decode('utf-8', 'replace')
    if f'"date":"{today}"' not in html:  # the dated URL can lag; the undated page is sometimes newer
        alt = get(DF.format('').rstrip('/')).decode('utf-8', 'replace')
        if f'"date":"{today}"' in alt:
            html = alt
    p = w('df', f'df{tag(today)}.html')
    open(p, 'w', encoding='utf-8').write(html)
    shutil.copy(p, os.path.join(M8, f'dailyfaceoff_{today}_read{read[11:13]}{read[14:16]}Z.html'))  # git-ignored audit copy
    return p, read


def odds_stamp(today):
    fs = sorted(glob.glob(os.path.join(ODDS_OUT, f'nhl_odds_raw_{today.replace("-", "")}T*.csv')))
    return re.search(r'raw_(\w+)\.csv', fs[-1]).group(1) if fs else None


def stats(yday_official):
    moneypuck.download(2008)
    through = moneypuck.build(2008)
    py('models/v8_8/factors_hist.py', CITIES, yday_official, quiet=True)
    return through


def lock(today, official, suffix=''):
    """Run v8.8, v8.9 and v9.0 on slate_<today><suffix>.json. Never overwrites an existing forecast file."""
    sl = os.path.join(M8, f'slate_{today}{suffix}.json')
    f8 = os.path.join(M8, f'forecast_log_v8_8_{today}{suffix}.csv')
    f9 = os.path.join(M9, f'forecast_log_v8_9_{today}{suffix}.csv')
    f90 = os.path.join(M90, f'forecast_log_v9_0_{today}{suffix}.csv')
    for out, script, reg in ((f8, 'models/v8_8/model_f_daily.py', 'model_f_registry.json'), (f9, 'models/v8_9/model_f89_daily.py', 'model_f89_registry.json')):
        if os.path.exists(out):
            print('already locked, kept:', os.path.relpath(out, ROOT))
        else:
            py(script, CITIES, official, reg, sl, out, today)
    if not os.path.exists(f90):
        r = py('models/v9_0/model_f90_daily.py', f9, official, f90, check=False, quiet=True)
        print('v9.0 locked' if r.returncode == 0 else 'v9.0 FAILED (does not block the rest)')
    return f8, sl, f9


def plan(today, f9):
    st = odds_stamp(today)
    if not st:
        print('no odds pull for today yet: no betting plan')
        return
    py('betting/v2/plan.py', today, f9, os.path.join(ODDS_OUT, f'nhl_odds_raw_{st}.csv'))


def dashboard(today, f8, sl, official, f9, warnings):
    """Same steps as dashboard_v8_8/dash_refresh.sh, writing site/data.json directly."""
    J = w('dash', 'data.json')
    shutil.copy(SITE_JSON, J)
    shutil.copy(SITE_JSON, w('dash', f'data_pre_{utc_stamp("%m%d%H%M")}.json'))
    py('dashboard_v8_8/refresh_slate.py', J, today, odds_stamp(today) or 'none', f8, sl, official, cwd=w('dash'))
    d = json.load(open(J))
    d['warnings'] += [x for x in warnings if x]
    json.dump(d, open(J + '.tmp', 'w'), separators=(',', ':'), allow_nan=False)
    os.replace(J + '.tmp', J)
    py('dashboard_v8_8/embed_betplan.py', J, today, f9, cwd=w('dash'))
    py('dashboard_v8_8/add_market_track.py', J, cwd=w('dash'))
    py('dashboard_v8_8/check_data.py', J, cwd=w('dash'))  # stops here, leaving site/data.json untouched, if the file is not valid
    shutil.copy(J, SITE_JSON)
    shutil.copy(J, os.path.join(ROOT, 'dashboard_v8_8', 'data.json'))
    print('site/data.json updated')


def morning(today):
    yday = str(dt.date.fromisoformat(today) - dt.timedelta(days=1))
    games = nhl_api(yday, today)
    # 1) last night's finals, checked against each home team's season feed
    new_off = os.path.join(OFFICIAL, f'nhl_official_results_{SEASON}-{str(SEASON + 1)[2:]}_through_{yday}.csv')
    if os.path.exists(new_off):
        print('official results for', yday, 'already saved')
    else:
        py('models/v8_9/daily_steps.py', 'results', yday, latest_official(before=yday), new_off)
    # 2) grade yesterday's locks (append-only; already graded games are skipped)
    if os.path.exists(os.path.join(M8, f'forecast_log_v8_8_{yday}.csv')):
        py('models/v8_9/daily_steps.py', 'grade', yday, new_off)
        f90y = os.path.join(M90, f'forecast_log_v9_0_{yday}.csv')
        if os.path.exists(f90y):
            py('models/v9_0/grade_v90.py', f90y, new_off, check=False)
        py('betting/v2/grade_plan.py', new_off, check=False)
    # 3) stats through last night
    print('stats through', stats(new_off))
    if not games:
        print('No NHL games on', today); return
    # 4) today's slate with projected goalies, then lock
    dfp, read = goalie_page(today)
    sl = os.path.join(M8, f'slate_{today}.json')
    if not os.path.exists(sl):
        py('models/v8_9/daily_steps.py', 'slate', today, dfp, read, sl)
    f8, sl, f9 = lock(today, new_off)
    plan(today, f9)
    dashboard(today, f8, sl, new_off, f9, [f'Goalies read from Daily Faceoff at {read} UTC; unconfirmed starters can change before puck drop.'])


def goalies(today):
    off = latest_official()
    if not os.path.exists(os.path.join(M8, f'forecast_log_v8_8_{today}.csv')):
        raise SystemExit('No morning lock for today yet; run "morning" first.')
    save(f'{API}/score/{today}', w('nhlapi', f'score_{tag(today)}.json'))
    dfp, read = goalie_page(today)
    sl = os.path.join(M8, f'slate_{today}_r1300.json')
    if not os.path.exists(sl):
        py('models/v8_9/daily_steps.py', 'slate', today, dfp, read, sl)
    f8, sl, f9 = lock(today, off, '_r1300')
    plan(today, f9)
    lk = json.load(open(os.path.join(M8, f'slate_{today}.json')))[0]['goalie_read_utc'] if os.path.exists(os.path.join(M8, f'slate_{today}.json')) else '?'
    dashboard(today, f8, sl, off, f9, [f'1 PM goalie revision (goalies read {read} UTC). The 9 AM lock (goalies read {lk} UTC) is the graded forecast.'])


def odds(today, max_credits):
    if not os.environ.get('ODDS_API_KEY'):
        raise SystemExit('Set ODDS_API_KEY (The Odds API key) in the environment first. It is never written to a file.')
    f8 = os.path.join(M8, f'forecast_log_v8_8_{today}.csv')
    args = ['--date', today, '--game-markets', 'h2h,spreads', '--props', '--max-credits', max_credits, '--out', ODDS_OUT]
    if os.path.exists(f8):
        args += ['--forecast', f8]
    py('odds/v1/odds_nhl.py', *args)
    f9 = os.path.join(M9, f'forecast_log_v8_9_{today}.csv')
    if os.path.exists(f9):
        plan(today, f9)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('step', choices=['morning', 'goalies', 'odds', 'stats'])
    ap.add_argument('--date', default=None)
    ap.add_argument('--max-credits', default='40')
    a = ap.parse_args()
    day = a.date or str(today_et())
    if a.step == 'morning':
        morning(day)
    elif a.step == 'goalies':
        goalies(day)
    elif a.step == 'odds':
        odds(day, a.max_credits)
    else:
        print('stats through', stats(latest_official()))
