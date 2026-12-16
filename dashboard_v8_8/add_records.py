import sys
p=sys.argv[1]; s=open(p).read()
CSS=".recwrap{margin:14px 0}.rechead{display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:8px}.rectog{display:flex;gap:6px}.rectog button{font-size:12px;padding:6px 10px}.rectbl td,.rectbl th{padding:8px 10px}.rectbl td:nth-child(2){text-align:right}.recbig{font-size:18px;font-weight:800;font-variant-numeric:tabular-nums}.recpct{display:flex;align-items:center;gap:8px;justify-content:flex-end}.recpct .bar{width:70px}.recgroup td{color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:1px;text-align:left!important;padding-top:14px}.recsmall{font-size:11px;color:#f2cb8c}.reclast{font-variant-numeric:tabular-nums}"
HTML='<section id="records" class="panel recwrap" aria-labelledby="recTitle"><div class="rechead"><div><h2 id="recTitle" style="margin:0">Standing records</h2><div class="muted" id="recSub"></div></div><div class="rectog" role="group" aria-label="Record type"><button id="recLive" class="active" aria-pressed="true">Live picks</button><button id="recBack" aria-pressed="false">Backtest</button></div></div><div class="scroll"><table class="rectbl"><thead><tr><th>Model</th><th>Record</th><th>Win %</th><th>Last 7 days</th><th>Last 30 days</th><th>Last 10</th><th>Brier</th></tr></thead><tbody id="recBody"></tbody></table></div><p class="muted" id="recNote" style="margin:8px 0 0"></p></section>'
JS=r"""<script>
(()=>{const NAMES={F89:'F v8.9 · + smoothed goal rate',F_team:'F · Team (v8.8)',F_starter:'F · With named starters',A:'A · Original',B:'B · Expected goals',C:'C · Team goalie-adjusted',D:'D · Fitted challenger',F:'F · Team (v8.8)'};
const $=id=>document.getElementById(id);let mode='live';
const pct=x=>(x*100).toFixed(1)+'%';
function rec(rows){let w=0,l=0;rows.forEach(r=>{if(r.p===.5)return;((r.p>.5)===(r.y===1))?w++:l++});return{w,l,n:w+l}}
function addDays(s,k){const t=new Date(s+'T12:00:00Z');t.setUTCDate(t.getUTCDate()+k);return t.toISOString().slice(0,10)}
function cell(r){return r.n?`${r.w}-${r.l}`:'—'}
function build(rows,keys,latest){return keys.map(m=>{const R=rows.filter(r=>r.model===m&&r.p!=null&&!isNaN(r.p)).sort((a,b)=>a.date<b.date?-1:1);const all=rec(R);const brier=R.length?R.reduce((s,r)=>s+(r.p-r.y)**2,0)/R.length:null;
 const last7=rec(R.filter(r=>r.date>addDays(latest,-7))),last30=rec(R.filter(r=>r.date>addDays(latest,-30)));const l10=R.filter(r=>r.p!==.5).slice(-10).map(r=>((r.p>.5)===(r.y===1))?'W':'L');
 return{m,all,last7,last30,l10,brier,first:R.length?R[0].date:null}}).filter(x=>x.all.n).sort((a,b)=>b.all.n-a.all.n||(b.all.w/b.all.n)-(a.all.w/a.all.n))}
function row(x,extra){const wp=x.all.w/x.all.n;const small=x.all.n<30?' <span class="recsmall">small sample</span>':'';
 return `<tr><td><strong>${NAMES[x.m]||x.m}</strong>${small}${extra||''}<div class="muted" style="font-size:11px">since ${x.first}</div></td><td><span class="recbig">${x.all.w}-${x.all.l}</span></td><td><div class="recpct"><span>${pct(wp)}</span><span class="bar"><span style="width:${(wp*100).toFixed(0)}%"></span></span></div></td><td class="reclast">${cell(x.last7)}</td><td class="reclast">${cell(x.last30)}</td><td class="reclast" style="letter-spacing:1px">${x.l10.map(c=>`<span class="${c==='W'?'win':'loss'}">${c}</span>`).join('')}</td><td>${x.brier==null?'—':x.brier.toFixed(3)}</td></tr>`}
function render(){const body=$('recBody');if(!body)return;let html='',sub='',note='';
 if(mode==='live'){const rows=(d.new_audit||[]).map(a=>({...a,p:+a.p,y:+a.y}));const latest=rows.reduce((m,r)=>r.date>m?r.date:m,'');
  const live=build(rows,['F89','F_team','F_starter'],latest);html=live.map(x=>row(x)).join('');
  if(false&&(d.archived||[]).length){html+='<tr class="recgroup"><td colspan="7">Retired v8.6 models · one slate (Nov 25)</td></tr>'+d.archived.map(a=>{const w=Math.round(a.accuracy*a.n);return `<tr><td>${a.model}<div class="muted" style="font-size:11px">Nov 25 only</div></td><td><span class="recbig">${w}-${a.n-w}</span></td><td><div class="recpct"><span>${pct(a.accuracy)}</span><span class="bar"><span style="width:${(a.accuracy*100).toFixed(0)}%"></span></span></div></td><td>—</td><td>—</td><td>—</td><td>${a.brier.toFixed(3)}</td></tr>`}).join('')}
  sub=`Forecasts locked before puck drop, graded on official results through ${latest||'—'}.`;
  note='A win means the team the model gave a better than 50% chance won, including overtime and shootouts. Only models that still make daily forecasts are listed; retired models (A–D and the v8.6 challengers) are hidden here, and A–D remain in Backtest. Lower Brier is better (0.250 is a coin flip). Comparison only, not betting advice.'}
 else{const rows=[];(d.holdout||[]).forEach(h=>['A','B','C','D','F'].forEach(m=>{if(h[m]!=null)rows.push({date:h.date,model:m,p:+h[m],y:+h.y})}));const latest=rows.reduce((m,r)=>r.date>m?r.date:m,'');
  html=build(rows,['F','A','B','C','D'],latest).map(x=>row(x)).join('');
  const ds=(d.holdout||[]).map(h=>h.date).sort();sub=`Retroactive test on ${(d.holdout||[]).length} games, ${ds[0]||''} to ${ds[ds.length-1]||''}. These were not locked in advance.`;
  note='Backtest records show how each model would have done on recent games it was not trained on. Treat the live record as the real scorecard.'}
 body.innerHTML=html||'<tr><td colspan="7" class="muted">No graded forecasts yet.</td></tr>';$('recSub').textContent=sub;$('recNote').textContent=note;
 $('recLive').classList.toggle('active',mode==='live');$('recBack').classList.toggle('active',mode!=='live');$('recLive').setAttribute('aria-pressed',mode==='live');$('recBack').setAttribute('aria-pressed',mode!=='live')}
$('recLive').onclick=()=>{mode='live';render()};$('recBack').onclick=()=>{mode='back';render()};render()})();
</script>"""
import re
s=re.sub(r'<style id="recCss">.*?</style>','',s,flags=re.S)
s=re.sub(r'<section id="records".*?</section>','',s,flags=re.S)
s=re.sub(r'<script>\n\(\(\)=>\{const NAMES=.*?</script>','',s,flags=re.S)
s=s.replace('</style><body>','</style><style id="recCss">'+CSS+'</style><body>',1)
s=s.replace('<div id="kpis" class="grid"></div>','<div id="kpis" class="grid"></div>'+HTML,1)
s=s.replace('</body></html>',JS+'</body></html>',1)
open(p,'w').write(s); print('ok', s.count('id="records"'), s.count('const NAMES='))
# Dec 13: also refresh the model-vs-market tracker and its panel (Jamis asked for ongoing tracking). Never blocks the records step.
import subprocess
for cmd in (['python3','-I','/mnt/project-files/models/market_track/track.py'],['python3','-I','/mnt/project-files/dashboard_v8_8/add_mtrack.py',p]):
    r=subprocess.run(cmd,capture_output=True,text=True)
    print('market tracker:' if cmd[2].endswith('/track.py') else 'market panel:', 'ok' if r.returncode==0 else 'FAILED '+r.stderr[-300:])
