"""One-time move from the old page (data built into index.html) to data.json.
Usage: python3 -I export_data.py <old page.html> <data.json> [summary.json]
Works on the old-layout working copy and on the Beta page with data built in. Takes the page's data object
(const d=...), its odds block ({const O=...}) as d.odds, the "team stats through <date>" text as d.stats_through,
and the market tracker summary as d.market_track: models/market_track/summary.json when it exists, otherwise
the numbers read back from the page's own "Models vs the sportsbook market" table (as displayed, so rounded).
Nothing else changes: every value in the data object is copied as is, except NaN, which becomes null."""
import os as _os
def _repo():
    d = _os.path.dirname(_os.path.abspath(__file__))
    while not (_os.path.isdir(_os.path.join(d, 'models')) and (_os.path.isdir(_os.path.join(d, 'site')) or _os.path.isdir(_os.path.join(d, 'dashboard_v8_8')))) and _os.path.dirname(d) != d: d = _os.path.dirname(d)
    return d
_R = _os.environ.get('NHL_REPO', _repo()) + '/'  # repo root (was /mnt/project-files/)
_W = _os.environ.get('NHL_WORK', '/tmp' if _R.startswith('/mnt/project-files') else _os.path.join(_R, 'data', 'work')) + '/'  # working data (/tmp/ in the Claude workspace)
import html as H
import json
import math
import os
import re
import sys

src, out = sys.argv[1:3]
summary = sys.argv[3] if len(sys.argv) > 3 else _R+'models/market_track/summary.json'
s = open(src, encoding='utf-8').read()
i = s.index('const d=') + len('const d=')
d, _ = json.JSONDecoder().raw_decode(s[i:])
if '{const O=' in s:
    j = s.index('{const O=') + len('{const O=')
    d['odds'], _ = json.JSONDecoder().raw_decode(s[j:])
else:
    d.setdefault('odds', {'retrieved_utc': None, 'books': {}, 'games': {}})
m = re.search(r'team stats through ([A-Z][a-z]{2} \d+)', s)
if m:
    d['stats_through'] = m.group(1)


def txt(x):
    return H.unescape(re.sub(r'<[^>]+>', '', x)).strip()


def table_summary(page):
    """Read the market table back into the summary.json shape (only the fields the page shows)."""
    a = page.find("<section id='mtrack'")
    if a < 0:
        return None
    mt = page[a:page.index('</section>', a)]
    gen = re.search(r'updated ([^<]+)</div>', mt).group(1)
    models = []
    for tr in re.findall(r'<tr>(.*?)</tr>', re.search(r'<tbody>(.*?)</tbody>', mt, re.S).group(1), re.S):
        td = re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)
        main = lambda x: txt(re.split(r'<div', x)[0])  # noqa: E731
        sub = lambda x: [txt(y) for y in re.findall(r'<div[^>]*>(.*?)</div>', x)]  # noqa: E731
        g, first, last = re.search(r'(\d+) games · (\S+) to (\S+)</div>', td[0]).groups()
        ci = sub(td[3])[0].replace('95% CI ', '')
        gc, gk = [int(x) for x in main(td[5]).split('–')]
        dm, dk = [int(x) for x in main(td[6]).split('–')]
        w, l = [int(x) for x in main(td[7]).split('-')]
        mo = re.match(r'([+−])\$([\d.]+) on \$(\d+)', sub(td[7])[0])
        models.append(dict(
            model=txt(re.search(r'<strong>(.*?)</strong>', td[0]).group(1)), games=int(g), first=first, last=last,
            model_record=main(td[1]), market_record=sub(td[1])[0].replace('market ', ''),
            brier_model=float(main(td[2])), brier_mkt=float(sub(td[2])[0].replace('market ', '')),
            brier_diff=float(main(td[3])),
            brier_diff_ci95=[None, None] if ci == 'too few games' else [float(x) for x in ci.split(' to ')],
            logloss_model=float(main(td[4])), logloss_mkt=float(sub(td[4])[0].replace('market ', '')),
            games_model_closer=gc, games_mkt_closer=gk, disagreements=int(sub(td[6])[0].replace('of ', '')),
            disagree_model_right=dm, disagree_mkt_right=dk,
            paper_edge3=dict(bets=w + l, wins=w, profit=float(mo.group(2)) * (1 if mo.group(1) == '+' else -1)),
            locked_before_odds=sub(td[8])[0].replace('before odds ', ''), locked_before_start=main(td[8]),
            calibration=[]))
    cal = re.search(r'<summary[^>]*>Calibration · ([^<]+)</summary>(.*?)</details>', mt, re.S)
    if cal:
        rows = []
        for tr in re.search(r'<tbody>(.*?)</tbody>', cal.group(2), re.S).group(1).split('</tr>'):
            c = [txt(x) for x in re.findall(r'<td[^>]*>(.*?)</td>', tr)]
            if c:
                rows.append(dict(bin=c[0], n=int(c[1]), predicted=round(float(c[2][:-1]) / 100, 4),
                                 actual=round(float(c[3][:-1]) / 100, 4)))
        for x in models:
            if x['model'] == H.unescape(cal.group(1)):
                x['calibration'] = rows
    return dict(generated_utc=gen, models=models,
                note='Read back from the dashboard page\'s market table (values rounded as displayed there). '
                     'The next daily refresh replaces it with models/market_track/summary.json.')


if os.path.exists(summary):
    d['market_track'] = json.load(open(summary))
    how = 'summary.json'
else:
    d['market_track'] = table_summary(s)
    how = 'page table' if d['market_track'] else 'none'


def clean(x):
    if isinstance(x, float) and not math.isfinite(x):
        return None
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, list):
        return [clean(v) for v in x]
    return x


tmp = out + '.tmp'
json.dump(clean(d), open(tmp, 'w'), separators=(',', ':'), allow_nan=False)
os.replace(tmp, out)
print('exported', out, 'slate', d['schedule']['date'], 'odds games', len(d['odds'].get('games', {})),
      'stats through', d.get('stats_through'), 'market table from', how)
