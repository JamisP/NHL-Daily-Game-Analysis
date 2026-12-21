"""Check the dashboard's data file before publishing it.
Usage: python3 -I check_data.py <data.json>
Fails (exit 1) if the file is not strict JSON (no NaN or Infinity) or lacks what the page needs to draw.
Prints one summary line when it passes."""
import json
import sys

path = sys.argv[1]


def no_constants(c):
    raise ValueError(f'{c} is not valid JSON; write null instead')


try:
    d = json.load(open(path), parse_constant=no_constants)
except Exception as e:  # noqa: BLE001
    sys.exit(f'DATA CHECK FAILED {path}: {e}')

problems = []
need = {
    'slate': list, 'schedule': dict, 'stamp': str, 'results': list, 'new_audit': list, 'holdout': list,
    'players': list, 'v88': dict, 'f89': dict, 'betplan': dict, 'odds': dict, 'warnings': list,
}
for k, t in need.items():
    if not isinstance(d.get(k), t):
        problems.append(f'{k} missing or not a {t.__name__}')
if isinstance(d.get('schedule'), dict):
    for k in ('date', 'games'):
        if k not in d['schedule']:
            problems.append(f'schedule.{k} missing')
if isinstance(d.get('odds'), dict):
    for k in ('books', 'games'):
        if k not in d['odds']:
            problems.append(f'odds.{k} missing')
for i, g in enumerate(d.get('slate') or []):
    for k in ('away', 'home', 'time', 'F', 'goalies'):
        if k not in g:
            problems.append(f'slate[{i}].{k} missing')
if problems:
    sys.exit('DATA CHECK FAILED ' + path + ': ' + '; '.join(problems))
mt = d.get('market_track') or {}
print(f"data ok: {d['schedule']['date']}, {len(d['slate'])} games, {len(d['results'])} results, "
      f"odds {len(d['odds']['games'])} games, stats through {d.get('stats_through', '?')}, "
      f"market table {mt.get('generated_utc', 'missing')}")
