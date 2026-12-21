"""Build the NHL dashboard page. Usage: python3 -I build.py [out.html]   (default: ../index.html)

The page is static: when it opens it loads data.json, which dashboard_v8_8/dash_refresh.sh writes each day.
A daily refresh publishes data.json only; index.html changes only when the layout changes.

Sources (all in this folder):
  head.html    head and all CSS
  body.html    the Beta layout (Today, game page, Players, Pick 'Em, How the model works)
  mtrack.js    models vs the sportsbook market table, from d.market_track
  tabs.js      game detail tabs, players, results, model lab, odds and model vs market, Pick 'Em
  records.js   standing records
  betplan.js   bet plan
  app.js       Beta layer: Today, game verdicts, How the model works
All scripts run inside nhlStart(d) once data.json has loaded, in the order above."""
import os
import sys

B = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(B, '..', 'index.html'))


def src(name):
    with open(os.path.join(B, name), encoding='utf-8') as f:
        return f.read()


def guarded(name):
    # a failure in one panel is logged and does not stop the rest of the page
    return '// ===== ' + name + '\ntry{\n' + src(name) + '}catch(err){console.error(' + repr(name) + ',err)}\n'


LOADER = (
    "fetch('data.json').then(r=>{if(!r.ok)throw new Error('HTTP '+r.status);return r.json()}).then(nhlStart).catch(err=>{"
    "const c=document.getElementById('chips');"
    "if(c)c.insertAdjacentHTML('beforeend','<span class=\"chip alert\">Could not load data.json: '+String(err&&err.message||err).replace(/[<>&]/g,'')+'</span>');"
    "console.error(err)});\n"
)

script = ('<script>\n' + LOADER + 'function nhlStart(d){\n'
          + guarded('mtrack.js')
          + '// ===== tabs.js\n' + src('tabs.js')
          + guarded('records.js') + guarded('betplan.js') + guarded('app.js')
          + '}\n</script>')
page = src('head.html') + src('body.html') + script + '</body></html>\n'
with open(out, 'w', encoding='utf-8') as f:
    f.write(page)
print('wrote', out, len(page.encode()), 'bytes')
