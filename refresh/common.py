"""Shared helpers for the standalone NHL refresh: folders, downloads, Eastern dates."""
import os, sys, time, glob, subprocess, datetime as dt, urllib.request
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.environ.get('NHL_WORK', os.path.join(ROOT, 'data', 'work'))
ET = ZoneInfo('America/New_York')
SEASON = int(os.environ.get('NHL_SEASON', 2026))          # MoneyPuck season year (2026 = 2026-27)
SEASON_ID = f'{SEASON}{SEASON + 1}'                       # NHL API season id
OFFICIAL = os.path.join(ROOT, 'analysis_2026-11-30')      # dated official results CSVs live here
CITIES = os.path.join(ROOT, 'models', 'common', 'context_cities.py')
UA = {'User-Agent': 'Mozilla/5.0 (game-intelligence refresh)'}
os.environ.setdefault('NHL_REPO', ROOT)
os.environ.setdefault('NHL_WORK', WORK)


def w(*p):
    path = os.path.join(WORK, *p)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def today_et():
    return dt.datetime.now(ET).date()


def utc_stamp(fmt='%Y-%m-%dT%H:%MZ'):
    return dt.datetime.now(dt.timezone.utc).strftime(fmt)


def get(url, timeout=120, tries=3):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(3 * (i + 1))
    raise RuntimeError(f'GET failed: {url}: {last}')


def save(url, path, timeout=120):
    b = get(url, timeout=timeout)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.part', 'wb') as f:
        f.write(b)
    os.replace(path + '.part', path)
    return path


def py(script, *args, cwd=None, check=True, quiet=False):
    """Run a repo script with this Python, isolated (-I), with repo-relative folders."""
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, script), *map(str, args)], cwd=cwd or os.path.dirname(os.path.join(ROOT, script)),
                       check=False, capture_output=quiet, text=True)
    if check and r.returncode:
        if quiet:
            print(r.stdout[-2000:], r.stderr[-2000:])
        raise SystemExit(f'{script} failed (exit {r.returncode})')
    return r


def latest_official(before=None):
    """Newest dated official results CSV (optionally dated before a day)."""
    fs = sorted(f for f in glob.glob(os.path.join(OFFICIAL, 'nhl_official_results_*_through_????-??-??.csv'))
                if before is None or f[-14:-4] < before)
    return fs[-1] if fs else None
