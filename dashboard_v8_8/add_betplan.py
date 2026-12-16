import sys, re
p = sys.argv[1]; s = open(p).read()
CSS = ".bpwrap .bpbig{font-size:22px;font-weight:800}.bppick td,.bppick th{padding:8px 10px}.bpnote{font-size:12px;color:var(--muted)}.bpwarn{border-left:3px solid #f2cb8c;padding:8px 12px;background:#2a2516;border-radius:6px;margin:10px 0}.bptiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:10px 0}"
HTML = ('<div class="panel bpwrap" id="betplan"><div class="sectionhead"><h2>Betting plan · Model F v8.9</h2><span class="muted" id="bpStamp"></span></div>'
        '<div class="bpwarn" id="bpWarn"></div><div class="bptiles" id="bpTiles"></div><h3>Today\'s plan</h3><div class="scroll"><table class="bppick" id="bpPicks"></table></div>'
        '<p class="bpnote" id="bpRules"></p><details><summary class="muted">Every side considered today</summary><div class="scroll" style="max-height:420px"><table class="bppick" id="bpAll"></table></div></details>'
        '<h3 style="margin-top:14px">Plan history (paper results)</h3><div class="scroll"><table class="bppick" id="bpHist"></table></div>'
        '<h3 style="margin-top:14px">Model F v8.9 vs v8.8 tonight</h3><div class="scroll"><table class="bppick" id="bpF89"></table></div><!--/betplan--></div>')
JS = open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'betplan.js')).read()
s = re.sub(r'<style id="bpCss">.*?</style>', '', s, flags=re.S)
s = re.sub(r'<div class="panel bpwrap" id="betplan">.*?<!--/betplan--></div>', '', s, flags=re.S)
s = re.sub(r'<script id="bpJs">.*?</script>', '', s, flags=re.S)
s = s.replace('</style><body>', '</style><style id="bpCss">' + CSS + '</style><body>', 1)
s = s.replace('<section id="pickem" hidden>', '<section id="pickem" hidden>' + HTML, 1)
s = s.replace('</body></html>', '<script id="bpJs">' + JS + '</script></body></html>', 1)
open(p, 'w').write(s); print('ok', s.count('id="betplan"'), s.count('id="bpJs"'))
