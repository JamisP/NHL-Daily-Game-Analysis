"""Dashboard cleanup (Jamis, Dec 13): hide retired models; show the main model's pick on every game card.
Usage: python -I add_cleanup.py <html>
One-time page patch; the daily scripts leave it in place (refresh_slate only rewrites data). Safe to re-run.
Related daily changes: add_records.py lists only F89/F_team/F_starter (retired group off), and embed_betplan.py
now also embeds d.f90 from models/v9_0/forecast_log_v9_0_<date>[_r1300].csv when that file exists.
- Hides Model Lab's two archived panels (v8.6 prospective audit, v8.5 player holdout). Data stays in the page.
- Drops Models A-D (no forecasts since Nov 30) from the main-tab and model-vs-market model menus.
- Main tab: v8.9 is the default model; every game card gets a "v8.9 pick" pill, plus a "v9.0" pill when v9.0 has a
  forecast. Values are read in the browser from d.f89 / d.f90, so nothing has to be re-run daily."""
import sys
html = sys.argv[1]
s = open(html).read()

def rep(old, new, label, first=False):
    global s
    if new in s and not first: return print('already:', label)
    n = s.count(old)
    assert n == 1 or (first and n >= 1), ('pattern count', label, n)
    s = s.replace(old, new, 1); print('applied:', label)

for h in ['Archived prospective audit — separate', 'Archived v8.5 player holdout — conditional on actual participation']:
    rep(f'<div class="panel"><h2>{h}</h2>', f'<div class="panel" hidden><h2>{h}</h2>', 'hide panel: ' + h[:20])
rep('<select id="model"><option value="A">A · Original</option><option value="B" selected>B · Expected goals</option><option value="C">C · Team goalie-adjusted</option><option value="D">D · Fitted challenger</option><option value="F">F · v8.8 factor challenger</option>',
    '<select id="model"><option value="F89" selected>F v8.9 · main model</option><option value="F90">F v9.0 · challenger</option><option value="F">F · v8.8 factor challenger</option>', 'main model menu')
rep("const names={A:'Original Poisson',", "const names={F89:'v8.9 main model (with starters)',F90:'v9.0 challenger (+ lineup talent)',A:'Original Poisson',", 'main names')
rep('<option value="A">A · Original</option><option value="B">B · Expected goals</option><option value="C">C · Team goalie-adjusted</option><option value="D">D · Fitted challenger</option></select></label><label>Market <select id="mvmMarket">',
    '<option value="Fs">F · with named starters (scenario)</option></select></label><label>Market <select id="mvmMarket">', 'mvm menu A-D')
rep("$('model').value=d.preferred_model||'A';", "$('model').value='F89';", 'default model v8.9')
css = '.pickpills{display:flex;flex-wrap:wrap;gap:6px;margin:7px 0 2px}.pickpill{font-size:11px;padding:3px 8px;border-radius:20px;background:#0b1626cc;box-shadow:inset 0 0 0 1px #ffffff2e;color:#e8f0f8;white-space:nowrap}.pickpill b{color:#fff}.pickpill.main{box-shadow:inset 0 0 0 1px #8fd3a7;background:#0d2a1dcc}.pickpill em{font-style:normal;color:#9fb3c6}'
if '.pickpills{' in s: print('already: pill css')
else: rep('</style>', css + '</style>', 'pill css', first=True)
pillfn = ("d.slate.forEach(x=>{const k=x.away+'-'+x.home,a=(d.f89||{}).games||{},b=(d.f90||{}).games||{};x.F89=a[k]?a[k].p:null;x.F90=Number.isFinite(b[k])?b[k]:null});"
          "if(!d.slate.some(x=>Number.isFinite(x.F90))){const o=document.querySelector('#model option[value=F90]');if(o)o.remove()}\n"
          "function pills(g){let f=forecast(g);if(!f)return '';const P=[['F89','v8.9','main'],['F90','v9.0','']].filter(([k])=>Number.isFinite(f[k]));if(!P.length)return '';"
          "return '<div class=\"pickpills\">'+P.map(([k,l,c])=>{const p=f[k],t=p>=.5?g.home:g.away;return `<span class=\"pickpill ${c}\"><em>${l}${c?' pick':''}</em> <b>${esc(t)} ${pct(Math.max(p,1-p))}</b></span>`}).join('')+'</div>'}\n"
          "function renderCards(){")
rep("function renderCards(){", pillfn, 'pill fn')
rep('<span class="vs">AT</span><div class="teammini">${logo(g.home)}${g.home}</div></div>${p?', '<span class="vs">AT</span><div class="teammini">${logo(g.home)}${g.home}</div></div>${pills(g)}${p?', 'pill in card')
open(html, 'w').write(s)
