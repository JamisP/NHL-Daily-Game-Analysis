"""Moneyline underdog value screen (v1, 2026-12-06).

Reads Model F's forecast log for a date and the newest odds pull, then lists
moneyline sides (underdogs by default) whose price looks better than our
estimate of the true win chance. Writes a bet-slip CSV and appends candidates
to bet_log.csv (as 'candidate'; you fill in what you actually placed).

Our estimate of the win chance is deliberately conservative:
  1. F's home number minus a home-bias correction (week one: F was +2.7 pts
     too high on home teams vs the market).
  2. Blended with the market's no-vig consensus (F has not beaten the market,
     so it gets only MODEL_WEIGHT of the say).
Edge = estimate x best decimal price across books - 1.
Stake = fractional Kelly, capped per bet and per day.

This is analysis, not advice. Model F has no proven edge over the market yet.
"""
import argparse, glob, os, sys
from datetime import datetime, timezone
import numpy as np, pandas as pd

P = '/mnt/project-files/'
HERE = os.path.join(P, 'betting/v1')

ap = argparse.ArgumentParser()
ap.add_argument('--date', default=None, help='ET slate date YYYY-MM-DD (default: today UTC-5)')
ap.add_argument('--bankroll', type=float, default=1000.0)
ap.add_argument('--model-weight', type=float, default=0.5, help='share of F in the blend (0..1)')
ap.add_argument('--home-bias', type=float, default=0.0, help='points taken off F home number (0.027 fit stale-stat week one; fresh stats Dec 8 showed no lean)')
ap.add_argument('--min-edge', type=float, default=0.03)
ap.add_argument('--kelly', type=float, default=0.25)
ap.add_argument('--max-bet', type=float, default=0.01, help='max stake per bet, share of bankroll')
ap.add_argument('--max-day', type=float, default=0.03, help='max total stake per day, share of bankroll')
ap.add_argument('--max-odds-age-h', type=float, default=3.0)
ap.add_argument('--include-favorites', action='store_true')
ap.add_argument('--books', default=None, help='comma list of books you can bet at (default: all in the pull)')
ap.add_argument('--odds', default=None, help='raw odds CSV (default: newest)')
ap.add_argument('--forecast', default=None, help='forecast CSV (default: 9 AM log for the date)')
ap.add_argument('--no-log', action='store_true')
a = ap.parse_args()

now = datetime.now(timezone.utc)
date = a.date or (pd.Timestamp(now) - pd.Timedelta(hours=5)).strftime('%Y-%m-%d')

# forecasts: 9 AM lock for the date (revisions are not the graded forecast)
fc_files = [a.forecast] if a.forecast else glob.glob(P + f'models/v8_8/forecast_log_v8_8_{date}.csv')
if not fc_files:
    sys.exit(f'No forecast log for {date}')
fc = pd.read_csv(fc_files[0], dtype={'game_id': str})

odds_file = a.odds or sorted(glob.glob(P + 'odds/v1/output/nhl_odds_raw_*.csv'))[-1]
raw = pd.read_csv(odds_file)
raw = raw[raw.market == 'h2h'].copy()
if a.books:
    raw = raw[raw.book.isin(a.books.split(','))]
retrieved = pd.to_datetime(raw.retrieved_utc, utc=True).max()
age_h = (pd.Timestamp(now) - retrieved).total_seconds() / 3600
raw['is_home'] = raw.side == raw.home
raw['dec'] = np.where(raw.american_price > 0, 1 + raw.american_price / 100, 1 + 100 / raw.american_price.abs())
raw['imp'] = 1 / raw.dec

rows = []
for _, g in fc.iterrows():
    o = raw[raw.home_abbr == g.home]
    if o.empty:
        continue
    start = pd.to_datetime(o.start_utc.iloc[0], utc=True)
    # consensus no-vig home prob: per book, then mean
    pb = o.pivot_table(index='book', columns='is_home', values='imp', aggfunc='last').dropna()
    mkt_home = float((pb[True] / (pb[True] + pb[False])).mean())
    f_home = float(g.F_team_home) - a.home_bias
    est_home = a.model_weight * f_home + (1 - a.model_weight) * mkt_home
    for is_home, team, est, mkt in [(True, g.home, est_home, mkt_home), (False, g.away, 1 - est_home, 1 - mkt_home)]:
        s = o[o.is_home == is_home]
        b = s.loc[s.dec.idxmax()]
        edge = est * b.dec - 1
        kelly = max(edge / (b.dec - 1), 0) * a.kelly
        rows.append(dict(date_et=date, game_id=g.game_id, matchup=f'{g.away}@{g.home}', start_utc=start.strftime('%Y-%m-%dT%H:%MZ'),
                         team=team, venue='home' if is_home else 'away', underdog=mkt < 0.5,
                         F_raw=round(float(g.F_team_home) if is_home else 1 - float(g.F_team_home), 3),
                         market_novig=round(mkt, 3), our_est=round(est, 3),
                         best_book=b.book, best_american=int(b.american_price), best_dec=round(b.dec, 3),
                         breakeven=round(1 / b.dec, 3), edge=round(edge, 3),
                         started=start <= pd.Timestamp(now), kelly_frac=kelly))
df = pd.DataFrame(rows)
cand = df[(df.edge >= a.min_edge) & (~df.started)]
if not a.include_favorites:
    cand = cand[cand.underdog]
cand = cand.sort_values('edge', ascending=False).copy()
cand['stake'] = (np.minimum(cand.kelly_frac, a.max_bet) * a.bankroll).round(2)
# daily cap: scale down if over
tot = cand.stake.sum(); cap = a.max_day * a.bankroll
if tot > cap:
    cand['stake'] = (cand.stake * cap / tot).round(2)

print(f'Slate {date} | odds {os.path.basename(odds_file)} retrieved {retrieved:%Y-%m-%d %H:%MZ} ({age_h:.1f} h old)')
print(f'Settings: F weight {a.model_weight}, home bias -{a.home_bias}, min edge {a.min_edge}, {a.kelly} Kelly, '
      f'cap {a.max_bet:.0%}/bet {a.max_day:.0%}/day, bankroll {a.bankroll:.0f}')
if age_h > a.max_odds_age_h:
    print(f'!! Odds are {age_h:.1f} h old. Prices move; pull fresh odds before acting (odds_nhl.py).')
cols = ['matchup', 'start_utc', 'team', 'venue', 'underdog', 'F_raw', 'market_novig', 'our_est', 'best_book', 'best_american', 'breakeven', 'edge']
print('\nAll sides:'); print(df[cols + ['started']].to_string(index=False))
print('\nCandidates:'); print(cand[cols + ['stake']].to_string(index=False) if len(cand) else '  none pass the filters')

stamp = now.strftime('%Y%m%dT%H%M%SZ')
os.makedirs(os.path.join(HERE, 'slips'), exist_ok=True)
df.to_csv(os.path.join(HERE, 'slips', f'screen_{date}_{stamp}.csv'), index=False)
if not a.no_log and len(cand):
    log = os.path.join(HERE, 'bet_log.csv')
    out = cand.assign(screened_utc=stamp, odds_file=os.path.basename(odds_file), status='candidate',
                      placed_book='', placed_american='', placed_stake='', closing_american='', result='', profit='')
    out = out.drop(columns=['kelly_frac', 'started'])
    out.to_csv(log, mode='a', header=not os.path.exists(log), index=False)
    print(f'\nAppended {len(out)} candidates to bet_log.csv')
