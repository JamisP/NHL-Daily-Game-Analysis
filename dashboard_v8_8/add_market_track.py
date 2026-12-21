"""Models vs the sportsbook market, for the dashboard.
Usage: python3 -I add_market_track.py <data.json>
Re-runs models/market_track/track.py (it reads the append-only logs and saved odds pulls and writes only its own
folder), then copies models/market_track/summary.json into d.market_track, which the page draws as the
"Models vs the sportsbook market" table and the Today scorecard. If track.py fails, the last summary.json is used
and the failure is printed: this step never blocks the refresh. Replaces add_records.py + add_mtrack.py."""
import os as _os
def _repo():
    d = _os.path.dirname(_os.path.abspath(__file__))
    while not (_os.path.isdir(_os.path.join(d, 'models')) and (_os.path.isdir(_os.path.join(d, 'site')) or _os.path.isdir(_os.path.join(d, 'dashboard_v8_8')))) and _os.path.dirname(d) != d: d = _os.path.dirname(d)
    return d
_R = _os.environ.get('NHL_REPO', _repo()) + '/'  # repo root (was /mnt/project-files/)
_W = _os.environ.get('NHL_WORK', '/tmp' if _R.startswith('/mnt/project-files') else _os.path.join(_R, 'data', 'work')) + '/'  # working data (/tmp/ in the Claude workspace)
import json
import math
import os
import subprocess
import sys

path = sys.argv[1]
T = _R+'models/market_track/'
r = subprocess.run([sys.executable, '-I', T + 'track.py'], capture_output=True, text=True)
print('market tracker:', 'ok' if r.returncode == 0 else 'FAILED ' + r.stderr[-300:])
d = json.load(open(path))
if os.path.exists(T + 'summary.json'):
    d['market_track'] = json.load(open(T + 'summary.json'))
    print('market panel: summary of', d['market_track'].get('generated_utc'))
else:
    print('market panel: no summary.json, keeping the previous one')


def clean(x):
    if isinstance(x, float) and not math.isfinite(x):
        return None
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, list):
        return [clean(v) for v in x]
    return x


tmp = path + '.tmp'
json.dump(clean(d), open(tmp, 'w'), separators=(',', ':'), allow_nan=False)
os.replace(tmp, path)
