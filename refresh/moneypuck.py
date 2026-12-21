"""Download MoneyPuck game logs and build the working tables the daily models read.

Replaces the Claude-only rebuild from uploaded "Hockey Data" zips. Everything comes from moneypuck.com:
  careers/gameByGame/all_teams.csv                     team game logs by situation, 2008 on
  seasonSummary/<year>/regular/goalies.csv             goalie ids per season
  careers/gameByGame/regular/goalies/<playerId>.csv    each goalie's game log
Builds (in data/work/, the old /tmp/ folders):
  nhl_hist/all_team_sk.csv.gz, nhl_hist/all_goalie.csv.gz   inputs to models/v8_8/factors_hist.py
  agg/team_sk.csv.gz, agg/goalie.csv.gz                     inputs to the v8.9 A-D components
  nhl_raw/go/<season>.csv                                   current-season goalie names and teams
Past seasons' goalie files are downloaded once; goalies active this season are refreshed every run.
mp_direct.py (Dec 9) checked these files against the uploaded ones: goals and faceoffs identical except rare
1-unit differences, xG within 0.003 per game on average.

Usage: python refresh/moneypuck.py [--first 2008]
"""
import os, sys, glob, argparse
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SEASON, w, save  # noqa: E402

MP = 'https://moneypuck.com/moneypuck/playerData'
K = ['gameId', 'season', 'gameDate', 'playerTeam', 'opposingTeam', 'home_or_away', 'situation']


def regular(df):
    return df[(df.gameId // 10000) % 100 == 2]


def download(first):
    print('MoneyPuck team game logs...', flush=True)
    save(f'{MP}/careers/gameByGame/all_teams.csv', w('mp', 'all_teams.csv'), timeout=600)
    ids, cur = set(), set()
    for y in range(first, SEASON + 1):
        p = w('mp', 'summary', f'goalies_{y}.csv')
        if y == SEASON or not os.path.exists(p):
            save(f'{MP}/seasonSummary/{y}/regular/goalies.csv', p)
        s = set(pd.read_csv(p, usecols=['playerId']).playerId)
        ids |= s
        if y == SEASON:
            cur = s
    todo = [i for i in ids if i in cur or not os.path.exists(w('mp', 'goalies', f'{i}.csv'))]

    def one(i):
        try:
            save(f'{MP}/careers/gameByGame/regular/goalies/{i}.csv', w('mp', 'goalies', f'{i}.csv'), timeout=60)
            return True
        except RuntimeError:
            return False
    with ThreadPoolExecutor(8) as ex:
        ok = list(ex.map(one, todo))
    print(f'goalie game logs: {sum(ok)} of {len(todo)} downloaded ({len(ids)} goalies since {first})')
    if len(todo) - sum(ok) > 3:
        raise SystemExit('Too many goalie downloads failed; stopping before building partial tables.')


def build(first):
    a = pd.read_csv(w('mp', 'all_teams.csv'), low_memory=False)
    a = regular(a[a.season >= first]).rename(columns={'xGoalsFor': 'I_F_xGoals', 'goalsFor': 'I_F_goals', 'faceOffsWonFor': 'I_F_faceOffsWon'})
    hs = a[a.situation.isin(['all', '5on5', '5on4', '4on5'])][K + ['I_F_xGoals', 'I_F_goals', 'I_F_faceOffsWon']]
    hs.to_csv(w('nhl_hist', 'all_team_sk.csv.gz'), index=False)
    a[a.situation.isin(['all', '5on4'])][K + ['I_F_xGoals', 'I_F_goals']].to_csv(w('agg', 'team_sk.csv.gz'), index=False)
    g = pd.concat([pd.read_csv(f) for f in glob.glob(w('mp', 'goalies', '*.csv'))], ignore_index=True)
    g = regular(g[(g.season >= first) & (g.situation == 'all')]).drop_duplicates(['playerId', 'gameId'])
    g[['playerId', 'gameId', 'playerTeam', 'situation', 'icetime', 'xGoals', 'goals']].to_csv(w('nhl_hist', 'all_goalie.csv.gz'), index=False)
    g[['name', 'gameId', 'season', 'gameDate', 'playerTeam', 'situation', 'icetime', 'xGoals', 'goals']].to_csv(w('agg', 'goalie.csv.gz'), index=False)
    g[g.season == SEASON].to_csv(w('nhl_raw', 'go', f'{SEASON}.csv'), index=False)
    cur = a[a.season == SEASON]
    print(f'team rows {len(hs)}, goalie rows {len(g)}, this season through {cur.gameDate.max()}')
    return str(cur.gameDate.max())


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--first', type=int, default=2008)
    ap.add_argument('--skip-download', action='store_true')
    x = ap.parse_args()
    if not x.skip_download:
        download(x.first)
    build(x.first)
