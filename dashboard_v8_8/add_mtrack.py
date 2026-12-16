"""Dashboard panel: models vs the sportsbook market. Usage: python -I add_mtrack.py <html>
Reads models/market_track/summary.json (run models/market_track/track.py first). Run after add_records.py.
Rendered as static HTML; re-running replaces the previous panel."""
import sys, json, re, html as H
p = sys.argv[1]; s = open(p).read()
S = json.load(open('/mnt/project-files/models/market_track/summary.json'))
e = H.escape
def sign(x): return ('+' if x > 0 else '') + f'{x:.4f}'
def money(x): return ('+$' if x >= 0 else '−$') + f'{abs(x):.2f}'
rows = []
for m in S['models']:
    ci = m['brier_diff_ci95']; cis = f"{sign(ci[0])} to {sign(ci[1])}" if ci[0] is not None else 'too few games'
    verdict = ('market better' if ci[0] is not None and ci[0] > 0 else 'model better' if ci[1] is not None and ci[1] < 0 else 'no clear difference yet')
    pe = m['paper_edge3']
    rows.append(f"<tr><td><strong>{e(m['model'])}</strong><div class='muted' style='font-size:11px'>{m['games']} games · {m['first']} to {m['last']}</div></td>"
                f"<td class='mtn'>{m['model_record']}<div class='muted'>market {m['market_record']}</div></td>"
                f"<td class='mtn'>{m['brier_model']:.3f}<div class='muted'>market {m['brier_mkt']:.3f}</div></td>"
                f"<td class='mtn'>{sign(m['brier_diff'])}<div class='muted'>95% CI {cis}</div><div class='mtv'>{verdict}</div></td>"
                f"<td class='mtn'>{m['logloss_model']:.3f}<div class='muted'>market {m['logloss_mkt']:.3f}</div></td>"
                f"<td class='mtn'>{m['games_model_closer']}–{m['games_mkt_closer']}</td>"
                f"<td class='mtn'>{m['disagree_model_right']}–{m['disagree_mkt_right']}<div class='muted'>of {m['disagreements']}</div></td>"
                f"<td class='mtn'>{pe['wins']}-{pe['bets']-pe['wins']}<div class='muted'>{money(pe['profit'])} on ${pe['bets']}</div></td>"
                f"<td class='mtn'>{m['locked_before_start']}<div class='muted'>before odds {m['locked_before_odds']}</div></td></tr>")
main = next((m for m in S['models'] if 'main' in m['model']), S['models'][0])
cal = ''.join(f"<tr><td>{c['bin']}</td><td class='mtn'>{c['n']}</td><td class='mtn'>{c['predicted']*100:.1f}%</td><td class='mtn'>{c['actual']*100:.1f}%</td></tr>" for c in main['calibration'])
CSS = ".mtn{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}.mtn .muted{font-size:11px}.mtv{font-size:11px;color:#f2cb8c}#mtrack details{margin-top:10px}"
HTML = (f"<section id='mtrack' class='panel recwrap' aria-labelledby='mtTitle'><div class='rechead'><div><h2 id='mtTitle' style='margin:0'>Models vs the sportsbook market</h2>"
        f"<div class='muted'>Every locked forecast scored against the FanDuel/DraftKings no-vig line on the same games · updated {e(S['generated_utc'])}</div></div></div>"
        "<div class='scroll'><table class='rectbl'><thead><tr><th>Model</th><th>Picks right</th><th>Brier</th><th>Brier gap (model − market)</th><th>Log loss</th>"
        "<th>Games closer (model–market)</th><th>When they disagree (model–market right)</th><th>Paper bets, edge ≥3%, $1 flat</th><th>Locked before puck drop</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></div>"
        f"<details><summary class='muted'>Calibration · {e(main['model'])}</summary><div class='scroll'><table class='rectbl'><thead><tr><th>Favorite's chance</th><th>Games</th><th>Predicted</th><th>Actually won</th></tr></thead><tbody>{cal}</tbody></table></div></details>"
        "<p class='muted' style='margin:8px 0 0'>How to read it: lower Brier and log loss are better; a negative Brier gap means the model beat the market. "
        "The market line is the average no-vig moneyline probability at FanDuel and DraftKings from the last odds pull before puck drop (it includes overtime and shootouts), "
        "a tough benchmark, since betting lines are among the most accurate public forecasts in sports (these are midday lines, not closing lines). The 95% interval comes from resampling games; while it spans zero, the gap is noise. "
        "Paper bets put $1 on whichever side the model rates 3+ points above the market, at the better of the FanDuel/DraftKings prices. "
        "Forecasts are timestamped and locked before puck drop and are never edited; the model never sees the odds. Method and files: models/market_track/.</p></section>")
s = re.sub(r'<style id="mtCss">.*?</style>', '', s, flags=re.S)
s = re.sub(r"<section id='mtrack'.*?</section>", '', s, flags=re.S)
s = s.replace('</style><body>', '</style><style id="mtCss">' + CSS + '</style><body>', 1)
i = s.index('<section id="records"'); j = s.index('</section>', i) + len('</section>')
s = s[:j] + HTML + s[j:]
open(p, 'w').write(s); print('ok', s.count("id='mtrack'"))
