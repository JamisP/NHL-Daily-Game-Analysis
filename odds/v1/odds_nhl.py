"""NHL-only sportsbook odds connector (v1) using The Odds API (the-odds-api.com, official v4 API).

Safety rules built in:
  * The API key is read only from the ODDS_API_KEY environment variable or a hidden prompt.
    It is never written to any file, printed, or included in error messages.
  * Only sport icehockey_nhl is ever requested.
  * Every paid request is checked against a credit budget (--max-credits) before it is sent.
    The free /events endpoint is used to list games; it costs 0 credits.
  * Raw American prices are stored exactly as returned, with the book's last_update and our retrieval time.
  * No-vig probabilities are computed only for complete two-way markets
    (both sides present, same book, same market, same player, same line).
  * Output files are new timestamped files; nothing existing is overwritten. Forecast logs are only read.
  * No betting recommendations are produced. The comparison file shows numbers side by side, nothing more.

Credit cost (per The Odds API docs): cost = markets x regions, and when `bookmakers` is given,
every group of up to 10 bookmakers counts as one region. So 10 books cost the same as 2.
Event (prop) requests are billed on markets actually returned. Empty responses cost nothing.

Usage:
  export ODDS_API_KEY=...            # or leave unset to be prompted (hidden)
  python odds_nhl.py --dry-run       # show the plan and estimated credits, no key needed, no request sent
  python odds_nhl.py                 # moneyline for today's (ET) games, default 10 books, ~1 credit
  python odds_nhl.py --props         # + anytime goal and shots-on-goal per game, ~2 credits per game
  python odds_nhl.py --books fanduel,draftkings
  python odds_nhl.py --forecast ../../models/v8_8/forecast_log_v8_8.csv   # adds side-by-side comparison
"""
import argparse, csv, getpass, json, os, sys, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

BASE = 'https://api.the-odds-api.com/v4/sports/icehockey_nhl'
SPORT = 'icehockey_nhl'
# 10 books = 1 region of cost. All are in The Odds API "us"/"us2" regions and available on standard plans.
DEFAULT_BOOKS = ['fanduel', 'draftkings', 'betmgm', 'betrivers', 'espnbet',
                 'hardrockbet', 'ballybet', 'bovada', 'betonlineag', 'lowvig']
# Listed by The Odds API as paid-subscription only; add with --books if your plan includes them.
PAID_ONLY_BOOKS = ['williamhill_us', 'fanatics', 'circasports']
GAME_MARKETS = ['h2h']                     # NHL h2h is the two-way moneyline including OT/shootout
PROP_MARKETS = ['player_goal_scorer_anytime', 'player_shots_on_goal']
ET = ZoneInfo('America/New_York')

TEAM_ABBR = {
    'Anaheim Ducks': 'ANA', 'Boston Bruins': 'BOS', 'Buffalo Sabres': 'BUF', 'Calgary Flames': 'CGY',
    'Carolina Hurricanes': 'CAR', 'Chicago Blackhawks': 'CHI', 'Colorado Avalanche': 'COL',
    'Columbus Blue Jackets': 'CBJ', 'Dallas Stars': 'DAL', 'Detroit Red Wings': 'DET',
    'Edmonton Oilers': 'EDM', 'Florida Panthers': 'FLA', 'Los Angeles Kings': 'LAK', 'Minnesota Wild': 'MIN',
    'Montreal Canadiens': 'MTL', 'Montréal Canadiens': 'MTL', 'Nashville Predators': 'NSH',
    'New Jersey Devils': 'NJD', 'New York Islanders': 'NYI', 'New York Rangers': 'NYR', 'Ottawa Senators': 'OTT',
    'Philadelphia Flyers': 'PHI', 'Pittsburgh Penguins': 'PIT', 'San Jose Sharks': 'SJS', 'Seattle Kraken': 'SEA',
    'St Louis Blues': 'STL', 'St. Louis Blues': 'STL', 'Tampa Bay Lightning': 'TBL', 'Toronto Maple Leafs': 'TOR',
    'Utah Hockey Club': 'UTA', 'Utah Mammoth': 'UTA', 'Vancouver Canucks': 'VAN', 'Vegas Golden Knights': 'VGK',
    'Washington Capitals': 'WSH', 'Winnipeg Jets': 'WPG',
}


class Budget:
    def __init__(self, cap):
        self.cap, self.used, self.remaining = cap, 0, None

    def allows(self, est):
        return self.used + est <= self.cap and (self.remaining is None or self.remaining >= est)

    def record(self, headers, est):
        try:
            self.used += int(headers.get('x-requests-last', est))
        except (TypeError, ValueError):
            self.used += est
        try:
            if headers.get('x-requests-remaining') is not None:
                self.remaining = int(float(headers['x-requests-remaining']))
        except ValueError:
            pass


def american_to_implied(p):
    p = float(p)
    return 100.0 / (p + 100.0) if p > 0 else -p / (-p + 100.0)


def iso(d):
    return d.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def get(path, params, key):
    """GET with the key added only at request time. Errors never include the URL (which holds the key)."""
    q = urllib.parse.urlencode({**params, 'apiKey': key})
    req = urllib.request.Request(f'{BASE}{path}?{q}', headers={'User-Agent': 'nhl-odds-client/1'})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, dict(r.headers), json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), None
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return None, {}, type(e).__name__


def unpack(event, books, retrieved, rows):
    if event.get('sport_key', SPORT) != SPORT:
        return
    for b in event.get('bookmakers', []):
        if b.get('key') not in books:
            continue
        for m in b.get('markets', []):
            for o in m.get('outcomes', []):
                rows.append(dict(
                    event_id=event['id'], start_utc=event['commence_time'],
                    away=event['away_team'], home=event['home_team'],
                    away_abbr=TEAM_ABBR.get(event['away_team'], ''), home_abbr=TEAM_ABBR.get(event['home_team'], ''),
                    book=b['key'], market=m['key'], player=o.get('description', ''), side=o['name'],
                    line='' if o.get('point') is None else o['point'], american_price=o['price'],
                    book_last_update_utc=m.get('last_update', b.get('last_update', '')),
                    retrieved_utc=retrieved))


def no_vig(rows):
    """Pairs complete two-way markets only. Anytime-goal (Yes-only) markets are never de-vigged."""
    groups = {}
    for r in rows:
        if r['market'] == 'h2h':
            ln = ''
        elif r['market'] == 'spreads':          # home -1.5 pairs with away +1.5
            ln = str(abs(float(r['line']))) if r['line'] != '' else ''
        else:
            ln = str(r['line'])
        k = (r['event_id'], r['book'], r['market'], r['player'], ln)
        groups.setdefault(k, []).append(r)
    out = []
    for (eid, book, market, player, line), g in groups.items():
        sides = {r['side'] for r in g}
        if len(g) != 2 or len(sides) != 2:
            continue                                  # incomplete or not two-way: skip
        if market in ('h2h', 'spreads'):
            if sides != {g[0]['home'], g[0]['away']}:
                continue
            if market == 'spreads' and abs(float(g[0]['line']) + float(g[1]['line'])) > 1e-9:
                continue
        elif sides != {'Over', 'Under'}:
            continue
        imp = [american_to_implied(r['american_price']) for r in g]
        tot = sum(imp)
        for r, p in zip(g, imp):
            out.append(dict(event_id=eid, start_utc=r['start_utc'], away_abbr=r['away_abbr'], home_abbr=r['home_abbr'],
                            book=book, market=market, player=player, line=r['line'], side=r['side'],
                            american_price=r['american_price'], implied_prob=round(p, 5),
                            overround=round(tot - 1, 5), no_vig_prob=round(p / tot, 5),
                            book_last_update_utc=r['book_last_update_utc'], retrieved_utc=r['retrieved_utc']))
    return out


def compare(nv, forecast_path):
    """Side-by-side home-win numbers: model vs each book's no-vig moneyline. Informational only."""
    fc = {}
    with open(forecast_path, newline='') as f:
        for r in csv.DictReader(f):
            fc[(r['away'], r['home'], r['start_utc'][:10])] = r
    out = []
    for r in nv:
        if r['market'] != 'h2h' or TEAM_ABBR.get(r['side']) != r['home_abbr']:
            continue
        m = fc.get((r['away_abbr'], r['home_abbr'], r['start_utc'][:10]))
        if not m:
            continue
        model_home = float(m['F_team_home'])
        out.append(dict(game_id=m['game_id'], away=r['away_abbr'], home=r['home_abbr'], start_utc=r['start_utc'],
                        model_version=m['model_version'], model_F_team_home=model_home, book=r['book'],
                        book_home_american=r['american_price'], book_no_vig_home=r['no_vig_prob'],
                        difference_model_minus_book=round(model_home - r['no_vig_prob'], 4),
                        model_forecast_utc=m['forecast_timestamp_utc'], odds_retrieved_utc=r['retrieved_utc']))
    return out


def write_csv(path, rows):
    if not rows:
        return None
    with path.open('x', newline='') as f:                         # 'x' = never overwrite
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    return str(path)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--date', default=datetime.now(ET).date().isoformat(), help='Slate date in US Eastern (YYYY-MM-DD)')
    p.add_argument('--books', default=','.join(DEFAULT_BOOKS), help='Comma-separated Odds API bookmaker keys')
    p.add_argument('--game-markets', default=','.join(GAME_MARKETS),
                   help='Game markets, e.g. h2h or h2h,spreads (each market adds 1 credit per 10 books)')
    p.add_argument('--props', action='store_true', help='Also pull anytime goal + shots on goal per game')
    p.add_argument('--prop-markets', default=','.join(PROP_MARKETS))
    p.add_argument('--max-credits', type=int, default=25, help='Hard cap on credits this run may spend')
    p.add_argument('--out', type=Path, default=Path('output'))
    p.add_argument('--forecast', type=Path, help='Forecast log CSV to compare against (read only)')
    p.add_argument('--dry-run', action='store_true', help='Print plan and credit estimate; send nothing')
    p.add_argument('--from-json', type=Path, help=argparse.SUPPRESS)   # offline testing with saved responses
    a = p.parse_args(argv)

    books = [b.strip() for b in a.books.split(',') if b.strip()]
    region_units = -(-len(books) // 10)
    props = [m.strip() for m in a.prop_markets.split(',') if m.strip()]
    start_et = datetime.fromisoformat(a.date).replace(tzinfo=ET)
    now = datetime.now(timezone.utc)
    t_from, t_to = max(start_et.astimezone(timezone.utc), now), (start_et + timedelta(days=1)).astimezone(timezone.utc)
    game_markets = [m.strip() for m in a.game_markets.split(',') if m.strip()]
    est_game = len(game_markets) * region_units
    est_prop = len(props) * region_units

    if a.dry_run:
        print(json.dumps(dict(sport=SPORT, date_et=a.date, books=books, game_markets=game_markets, region_units=region_units,
                              moneyline_credits=est_game,
                              prop_credits_per_game=est_prop if a.props else 0,
                              note='Prop cost is billed on markets returned; games already started are skipped.',
                              paid_only_books_not_in_default=PAID_ONLY_BOOKS, max_credits=a.max_credits), indent=1))
        return 0

    retrieved = now.isoformat(timespec='seconds')
    rows, errors, budget = [], [], Budget(a.max_credits)

    if a.from_json:
        data = json.loads(a.from_json.read_text())
        events = data['odds']
        for e in events:
            unpack(e, books, retrieved, rows)
        for e in data.get('event_odds', []):
            unpack(e, books, retrieved, rows)
    else:
        key = os.environ.get('ODDS_API_KEY') or getpass.getpass('Odds API key (hidden): ')
        if not key:
            raise SystemExit('No key provided')
        if t_from >= t_to:
            raise SystemExit('No upcoming games window left for that date')
        window = {'commenceTimeFrom': iso(t_from), 'commenceTimeTo': iso(t_to)}
        common = {'bookmakers': ','.join(books), 'oddsFormat': 'american', 'dateFormat': 'iso'}

        # Free: list today's games first, so we never pay for an empty slate.
        st, hdr, events = get('/events', window, key)
        if st != 200 or not isinstance(events, list):
            raise SystemExit(f'Event list failed: {st or events}')
        if not events:
            print(json.dumps(dict(events=0, rows=0, credits_used=0, note='No upcoming NHL games in window')))
            return 0

        if not budget.allows(est_game):
            raise SystemExit('Budget blocks the moneyline request')
        st, hdr, odds = get('/odds', {**common, **window, 'markets': ','.join(game_markets)}, key)
        budget.record(hdr, est_game)
        if st != 200 or not isinstance(odds, list):
            raise SystemExit(f'Moneyline request failed: {st or odds}')
        for e in odds:
            unpack(e, books, retrieved, rows)

        if a.props:
            for e in events:
                if datetime.fromisoformat(e['commence_time'].replace('Z', '+00:00')) <= datetime.now(timezone.utc):
                    continue
                if not budget.allows(est_prop):
                    errors.append('prop budget reached'); break
                st, hdr, ev = get(f"/events/{e['id']}/odds", {**common, 'markets': ','.join(props)}, key)
                budget.record(hdr, est_prop)
                if st != 200 or not isinstance(ev, dict):
                    errors.append(f'props {e["id"]}: {st or ev}')
                    if st in (401, 429):
                        break
                    continue
                unpack(ev, books, datetime.now(timezone.utc).isoformat(timespec='seconds'), rows)
        events = odds

    a.out.mkdir(parents=True, exist_ok=True)
    stamp = now.strftime('%Y%m%dT%H%M%SZ')
    nv = no_vig(rows)
    files = dict(raw=write_csv(a.out / f'nhl_odds_raw_{stamp}.csv', rows),
                 no_vig=write_csv(a.out / f'nhl_odds_novig_{stamp}.csv', nv))
    if a.forecast:
        files['comparison'] = write_csv(a.out / f'nhl_model_vs_market_{stamp}.csv', compare(nv, a.forecast))
    books_seen = sorted({r['book'] for r in rows})
    print(json.dumps(dict(events=len(events), rows=len(rows), books_returned=books_seen,
                          books_missing=[b for b in books if b not in books_seen],
                          credits_used=budget.used, credits_remaining=budget.remaining,
                          errors=errors, files=files), indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
