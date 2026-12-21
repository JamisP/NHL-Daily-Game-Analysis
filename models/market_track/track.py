"""Model vs sportsbook market tracker (started Dec 13 at Jamis's request).
Usage: python -I track.py            (re-reads everything; writes only files in this folder)
Inputs (all read-only):
  models/v8_8/results_log_v8_8.csv, models/v8_9/results_log_v8_9.csv, models/v9_0/results_log_v9_0.csv (graded, append-only)
  the locked forecast logs those grades came from (for the lock timestamp)
  odds/v1/output/nhl_odds_novig_<stamp>.csv + nhl_odds_raw_<stamp>.csv (FanDuel/DraftKings and other books)
Market probability for a game = average no-vig home-win probability of FanDuel and DraftKings (h2h, which includes OT/SO)
from the latest pull retrieved before the game's start. Also kept: all-books average, and best FD/DK price for each side.
Outputs: games.csv (one row per model x game), summary.json (what the dashboard shows)."""
import os as _os
def _repo():
    d = _os.path.dirname(_os.path.abspath(__file__))
    while not (_os.path.isdir(_os.path.join(d, 'models')) and (_os.path.isdir(_os.path.join(d, 'site')) or _os.path.isdir(_os.path.join(d, 'dashboard_v8_8')))) and _os.path.dirname(d) != d: d = _os.path.dirname(d)
    return d
_R = _os.environ.get('NHL_REPO', _repo()) + '/'  # repo root (was /mnt/project-files/)
_W = _os.environ.get('NHL_WORK', '/tmp' if _R.startswith('/mnt/project-files') else _os.path.join(_R, 'data', 'work')) + '/'  # working data (/tmp/ in the Claude workspace)
import glob, os, json, re
import numpy as np, pandas as pd
P = _R+''; M = P + 'models/'; OUT = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(20261213)

# ---------- market per game
rows = []
for f in sorted(glob.glob(P + 'odds/v1/output/nhl_odds_novig_*.csv')):
    stamp = re.search(r'novig_(\w+)\.csv', f).group(1)
    nv = pd.read_csv(f); nv = nv[nv.market == 'h2h']
    raw = pd.read_csv(f.replace('novig', 'raw'), usecols=['event_id', 'home']).drop_duplicates('event_id')
    nv = nv.merge(raw, on='event_id')
    nv = nv[nv.side == nv.home]  # home side rows
    nv['retrieved_utc'] = pd.to_datetime(nv.retrieved_utc, utc=True); nv['start_utc'] = pd.to_datetime(nv.start_utc, utc=True)
    nv = nv[nv.retrieved_utc < nv.start_utc]
    nv['stamp'] = stamp; rows.append(nv)
H = pd.concat(rows)
H['date'] = H.start_utc.dt.tz_convert('America/New_York').dt.strftime('%Y-%m-%d')
H = H[H.retrieved_utc == H.groupby(['date', 'away_abbr', 'home_abbr']).retrieved_utc.transform('max')]
fd = H[H.book.isin(['fanduel', 'draftkings'])]
mk = fd.groupby(['date', 'away_abbr', 'home_abbr']).agg(mkt=('no_vig_prob', 'mean'), books_fddk=('book', 'nunique'),
        odds_retrieved_utc=('retrieved_utc', 'first'), start_utc=('start_utc', 'first'), stamp=('stamp', 'first')).reset_index()
mk = mk.merge(H.groupby(['date', 'away_abbr', 'home_abbr']).no_vig_prob.mean().rename('mkt_all').reset_index())
# best FD/DK American price for each side, from raw
best = []
for st in mk.stamp.unique():
    r = pd.read_csv(P + f'odds/v1/output/nhl_odds_raw_{st}.csv'); r = r[(r.market == 'h2h') & r.book.isin(['fanduel', 'draftkings'])]
    r['dec'] = np.where(r.american_price > 0, 1 + r.american_price / 100, 1 + 100 / r.american_price.abs())
    r['is_home'] = r.side == r.home
    b = r.groupby(['away_abbr', 'home_abbr', 'is_home']).dec.max().unstack()
    b.columns = ['dec_away' if not c else 'dec_home' for c in b.columns]; b = b.reset_index(); b['stamp'] = st; best.append(b)
mk = mk.merge(pd.concat(best), on=['stamp', 'away_abbr', 'home_abbr'], how='left').rename(columns={'away_abbr': 'away', 'home_abbr': 'home'})

# ---------- locked, graded model forecasts
def lock_times(prefix, col, files):
    t = []
    for f in files:
        if os.path.exists(f):
            x = pd.read_csv(f); t.append(x[['game_id', 'forecast_timestamp_utc', col]].rename(columns={col: 'p_lock'}))
    return pd.concat(t) if t else pd.DataFrame(columns=['game_id', 'forecast_timestamp_utc', 'p_lock'])
models = []
r8 = pd.read_csv(M + 'v8_8/results_log_v8_8.csv'); r8 = r8[r8.F_team.notna()]
f8 = [M + 'v8_8/forecast_log_v8_8.csv'] + [f for f in sorted(glob.glob(M + 'v8_8/forecast_log_v8_8_2026-*.csv')) if re.search(r'\d{4}-\d\d-\d\d(_stats1207)?\.csv$', f) and not f.endswith('2026-12-08.csv')]
models.append(('v8.8 F', r8[['game_id', 'game_date_et', 'away', 'home', 'home_win', 'F_team']].rename(columns={'F_team': 'p'}), lock_times('v8_8', 'F_team_home', f8)))
r9 = pd.read_csv(M + 'v8_9/results_log_v8_9.csv')
f9 = [f for f in sorted(glob.glob(M + 'v8_9/forecast_log_v8_9_2026-*.csv')) if not f.endswith('_r1300.csv')]
models.append(('v8.9 F (main)', r9.rename(columns={'F89': 'p'})[['game_id', 'game_date_et', 'away', 'home', 'home_win', 'p']], lock_times('v8_9', 'F89_home', f9)))
# Dec 16 (Jamis chose it): bet plans use the goalie term only when both starters are Confirmed. Scored here from the same
# 9 AM locked v8.9 files (F89_no_starter_home unless both scenarios say Confirmed); results from results_log_v8_9.csv.
fl = pd.concat([pd.read_csv(f) for f in f9]).drop_duplicates('game_id')
conf = fl.away_goalie_scenario.astype(str).str.contains(r'\(Confirmed') & fl.home_goalie_scenario.astype(str).str.contains(r'\(Confirmed')
fl['p_rule'] = fl.F89_home.where(conf, fl.F89_no_starter_home)
rr = r9[['game_id', 'game_date_et', 'away', 'home', 'home_win']].merge(fl[['game_id', 'p_rule']], on='game_id').rename(columns={'p_rule': 'p'})
lt = fl[['game_id', 'forecast_timestamp_utc', 'p_rule']].rename(columns={'p_rule': 'p_lock'})
models.append(('v8.9 goalie-if-confirmed (bet plans)', rr, lt))
if os.path.exists(M + 'v9_0/results_log_v9_0.csv'):
    r10 = pd.read_csv(M + 'v9_0/results_log_v9_0.csv')
    f10 = [f for f in sorted(glob.glob(M + 'v9_0/forecast_log_v9_0_2026-*.csv')) if not f.endswith('_r1300.csv')]
    models.append(('v9.0 F (challenger)', r10.rename(columns={'F90': 'p'})[['game_id', 'game_date_et', 'away', 'home', 'home_win', 'p']], lock_times('v9_0', 'F90_home', f10)))

G = []
for name, r, lt in models:
    x = r.merge(lt.drop_duplicates('game_id'), on='game_id', how='left')
    x['lock_matches_grade'] = (x.p_lock - x.p).abs() < 1e-4
    x = x.merge(mk, left_on=['game_date_et', 'away', 'home'], right_on=['date', 'away', 'home'], how='inner')
    x['model'] = name; G.append(x)
G = pd.concat(G, ignore_index=True)
G['locked_before_odds'] = pd.to_datetime(G.forecast_timestamp_utc, utc=True) < G.odds_retrieved_utc
G['locked_before_start'] = pd.to_datetime(G.forecast_timestamp_utc, utc=True) < G.start_utc
y = G.home_win.astype(float)
clip = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
G['brier_model'] = (G.p - y) ** 2; G['brier_mkt'] = (G.mkt - y) ** 2
G['ll_model'] = -(y * np.log(clip(G.p)) + (1 - y) * np.log(1 - clip(G.p)))
G['ll_mkt'] = -(y * np.log(clip(G.mkt)) + (1 - y) * np.log(1 - clip(G.mkt)))
G['model_right'] = ((G.p > .5) == (y == 1)); G['mkt_right'] = ((G.mkt > .5) == (y == 1))
G['disagree'] = (G.p > .5) != (G.mkt > .5)
# paper bet: $1 on the side where model > market by >= 3 points (and every side where model > market), best FD/DK price
G['edge_home'] = G.p - G.mkt
G['bet_side'] = np.where(G.edge_home > 0, 'home', 'away')
G['bet_dec'] = np.where(G.edge_home > 0, G.dec_home, G.dec_away)
G['bet_won'] = np.where(G.edge_home > 0, y == 1, y == 0)
G['bet_profit'] = np.where(G.bet_won, G.bet_dec - 1, -1.0)
G = G.sort_values(['model', 'game_date_et', 'game_id'])
G.to_csv(os.path.join(OUT, 'games.csv'), index=False)

def boot(diff, n=4000):
    if len(diff) < 5: return [None, None]
    b = rng.choice(diff, (n, len(diff))).mean(1); return [round(float(np.percentile(b, 2.5)), 4), round(float(np.percentile(b, 97.5)), 4)]
S = {'generated_utc': pd.Timestamp.now(tz='UTC').strftime('%Y-%m-%dT%H:%MZ'), 'market_definition': 'FanDuel + DraftKings average no-vig home-win probability (moneyline, includes OT/SO), latest pull before puck drop', 'models': []}
for name, x in G.groupby('model', sort=False):
    d = (x.brier_model - x.brier_mkt).to_numpy()
    e3 = x[x.edge_home.abs() >= .03]
    cal = []
    fav = np.maximum(x.p, 1 - x.p); won = np.where(x.p >= .5, x.home_win == 1, x.home_win == 0)
    for lo, hi in [(.5, .55), (.55, .6), (.6, .65), (.65, .7), (.7, 1.01)]:
        m = (fav >= lo) & (fav < hi)
        if m.sum(): cal.append(dict(bin=f'{int(lo*100)}-{min(int(hi*100),100)}%', n=int(m.sum()), predicted=round(float(fav[m].mean()), 3), actual=round(float(won[m].mean()), 3)))
    dis = x[x.disagree]
    S['models'].append(dict(model=name, games=int(len(x)), first=x.game_date_et.min(), last=x.game_date_et.max(),
        model_record=f"{int(x.model_right.sum())}-{int((~x.model_right).sum())}", market_record=f"{int(x.mkt_right.sum())}-{int((~x.mkt_right).sum())}",
        brier_model=round(float(x.brier_model.mean()), 4), brier_mkt=round(float(x.brier_mkt.mean()), 4),
        brier_diff=round(float(d.mean()), 4), brier_diff_ci95=boot(d),
        logloss_model=round(float(x.ll_model.mean()), 4), logloss_mkt=round(float(x.ll_mkt.mean()), 4),
        games_model_closer=int((x.brier_model < x.brier_mkt).sum()), games_mkt_closer=int((x.brier_model > x.brier_mkt).sum()),
        disagreements=int(len(dis)), disagree_model_right=int(dis.model_right.sum()), disagree_mkt_right=int(dis.mkt_right.sum()),
        paper_all=dict(bets=int(x.bet_dec.notna().sum()), profit=round(float(x.bet_profit[x.bet_dec.notna()].sum()), 2)),
        paper_edge3=dict(bets=int(e3.bet_dec.notna().sum()), wins=int(e3.bet_won[e3.bet_dec.notna()].sum()), profit=round(float(e3.bet_profit[e3.bet_dec.notna()].sum()), 2)),
        calibration=cal,
        locked_before_odds=f"{int(x.locked_before_odds.sum())}/{len(x)}", locked_before_start=f"{int(x.locked_before_start.sum())}/{len(x)}",
        lock_matches_grade=f"{int(x.lock_matches_grade.sum())}/{len(x)}"))
json.dump(S, open(os.path.join(OUT, 'summary.json'), 'w'), indent=1)
for m in S['models']: print({k: v for k, v in m.items() if k != 'calibration'})
