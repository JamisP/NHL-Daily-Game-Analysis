"""Append-only grading of v9.0. Usage: python -I grade_v90.py <forecast_log_v9_0_DATE.csv> <official results csv>
Appends to results_log_v9_0.csv (game_id,game_date_et,away,home,home_win,F90,F89,graded_utc); skips game_ids already graded."""
import sys, os, csv, datetime as dt
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results_log_v9_0.csv')
f = list(csv.DictReader(open(sys.argv[1]))); res = {r['game_id']: r for r in csv.DictReader(open(sys.argv[2]))}
have = {r['game_id'] for r in csv.DictReader(open(P))} if os.path.exists(P) else set()
ts = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'); new = []
for r in f:
    o = res.get(r['game_id'])
    if r['game_id'] in have or not o: continue
    new.append([r['game_id'], r['game_date_et'], r['away'], r['home'], o['home_win'], r['F90_home'], r['F89_home'], ts])
w = not os.path.exists(P)
with open(P, 'a', newline='') as fh:
    c = csv.writer(fh)
    if w: c.writerow(['game_id', 'game_date_et', 'away', 'home', 'home_win', 'F90', 'F89', 'graded_utc'])
    c.writerows(new)
print('graded', len(new))
