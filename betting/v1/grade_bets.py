"""Grade bet_log.csv: fill result/profit from models/v8_8/results_log_v8_8.csv and
closing line value (CLV) from the last odds pull before each game's start.
Profit uses placed_american/placed_stake when you filled them in, else the screened
best price and suggested stake (paper result). Run any time; it only fills blanks."""
import glob, numpy as np, pandas as pd
P = '/mnt/project-files/'; LOG = P + 'betting/v1/bet_log.csv'
log = pd.read_csv(LOG, dtype=str).fillna('')
res = pd.read_csv(P + 'models/v8_8/results_log_v8_8.csv', dtype={'game_id': str}).drop_duplicates('game_id')
hw = dict(zip(res.game_id, res.home_win))
raw = pd.concat([pd.read_csv(f) for f in glob.glob(P + 'odds/v1/output/nhl_odds_raw_*.csv')])
raw = raw[(raw.market == 'h2h') & (pd.to_datetime(raw.retrieved_utc, utc=True) < pd.to_datetime(raw.start_utc, utc=True))]
dec = lambda a: 1 + a / 100 if a > 0 else 1 + 100 / abs(a)
for i, b in log.iterrows():
    am = float(b.placed_american or b.best_american); st = float(b.placed_stake or b.stake)
    started = pd.Timestamp.now(tz='UTC') >= pd.to_datetime(b.start_utc, utc=True)
    if started and not b.closing_american:
        o = raw[(raw.home_abbr == b.matchup.split('@')[1]) & (raw.start_utc.str[:16] == b.start_utc[:16].replace('Z', ''))]
        o = o[o.side.str.len() > 0]
        if len(o):
            last = o[o.retrieved_utc == o.retrieved_utc.max()]
            side = last[last.side.apply(lambda s: (s == last.home.iloc[0]) == (b.venue == 'home'))]
            if len(side):
                log.at[i, 'closing_american'] = str(int(side.american_price.median()))
    if not b.result and b.game_id in hw:
        won = (hw[b.game_id] == 1) == (b.venue == 'home')
        log.at[i, 'result'] = 'W' if won else 'L'
        log.at[i, 'profit'] = f'{(dec(am) - 1) * st if won else -st:.2f}'
log.to_csv(LOG, index=False)
g = log[log.result != '']
if len(g):
    pr = g.profit.astype(float); st = np.where(g.placed_stake != '', g.placed_stake, g.stake).astype(float)
    print(f'Graded {len(g)}: {(g.result=="W").sum()}-{(g.result=="L").sum()}, profit {pr.sum():.2f} on {st.sum():.2f} staked (ROI {pr.sum()/st.sum():.1%})')
    c = g[g.closing_american != '']
    if len(c):
        clv = [1/dec(float(x)) - 1/dec(float(p or q)) for x, p, q in zip(c.closing_american, c.placed_american, c.best_american)]
        print(f'Avg CLV (closing implied minus taken implied, + is good): {np.mean(clv):+.3f} over {len(c)} bets')
else:
    print('Nothing graded yet.')
