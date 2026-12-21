"""Replace 2026-27 rows in /tmp/nhl_hist and /tmp/agg with data downloaded directly from moneypuck.com.
Usage: python -I mp_direct.py <all_teams.csv> <goalie_dir>
 all_teams.csv : https://moneypuck.com/moneypuck/playerData/careers/gameByGame/all_teams.csv
 goalie_dir    : per-goalie files from moneypuck/playerData/careers/gameByGame/regular/goalies/<playerId>.csv
                 (ids from seasonSummary/2026/regular/goalies.csv)
Checked Dec 9 against the Dec 8 upload (games through Dec 7): team goals/faceoffs identical except
rare 1-unit differences, xG within 0.003 on average; goalie icetime/goals identical.
Older seasons are left untouched."""
import os as _os
def _repo():
    d = _os.path.dirname(_os.path.abspath(__file__))
    while not (_os.path.isdir(_os.path.join(d, 'models')) and (_os.path.isdir(_os.path.join(d, 'site')) or _os.path.isdir(_os.path.join(d, 'dashboard_v8_8')))) and _os.path.dirname(d) != d: d = _os.path.dirname(d)
    return d
_R = _os.environ.get('NHL_REPO', _repo()) + '/'  # repo root (was /mnt/project-files/)
_W = _os.environ.get('NHL_WORK', '/tmp' if _R.startswith('/mnt/project-files') else _os.path.join(_R, 'data', 'work')) + '/'  # working data (/tmp/ in the Claude workspace)
import sys, glob, pandas as pd
SEASON = 2026
a = pd.read_csv(sys.argv[1])
a = a[(a.season == SEASON) & ((a.gameId // 10000) % 100 == 2)]
a = a.rename(columns={'xGoalsFor': 'I_F_xGoals', 'goalsFor': 'I_F_goals', 'faceOffsWonFor': 'I_F_faceOffsWon'})
K = ['gameId', 'season', 'gameDate', 'playerTeam', 'opposingTeam', 'home_or_away', 'situation']
g = pd.concat([pd.read_csv(f) for f in glob.glob(sys.argv[2].rstrip('/') + '/*.csv')])
g = g[(g.season == SEASON) & (g.situation == 'all') & ((g.gameId // 10000) % 100 == 2)].drop_duplicates(['playerId', 'gameId'])

def patch(path, new):
    old = pd.read_csv(path)
    old = old[old.gameId // 1000000 != SEASON]
    out = pd.concat([old, new[old.columns]], ignore_index=True)
    out.to_csv(path, index=False)
    print(path, 'rows', len(out), 'max date', new.gameDate.max() if 'gameDate' in new else '')

hs = a[a.situation.isin(['all', '5on5', '5on4', '4on5'])]
patch(_W+'nhl_hist/all_team_sk.csv.gz', hs[K + ['I_F_xGoals', 'I_F_goals', 'I_F_faceOffsWon']])
patch(_W+'nhl_hist/all_goalie.csv.gz', g)
patch(_W+'agg/team_sk.csv.gz', a[a.situation.isin(['all', '5on4'])])
patch(_W+'agg/goalie.csv.gz', g)
