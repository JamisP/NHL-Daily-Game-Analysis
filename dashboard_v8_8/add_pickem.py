import sys,json
p=sys.argv[1]; s=open(p).read()
a='<button data-tab="players">Player intelligence</button>'; assert a in s
s=s.replace(a,'<button data-tab="pickem">Pick \'Em</button>'+a,1)
sec='''<section id="pickem" hidden><div class="panel"><div class="sectionhead"><h2>Daily Pick 'Em</h2><span class="muted" id="pkStatus">Connecting to your saved picks…</span></div><p class="muted">Your own picks, kept separate from every model forecast. Pick one team per game; a game locks at its scheduled puck drop. Picks are graded against official NHL final scores (shootout and overtime wins count as wins).</p><div id="pkTiles" class="grid"></div><div class="controls"><label>Slate <select id="pkDate"></select></label></div><div id="pkGames" class="pkgrid"></div></div>
<div class="panel"><h2>Your season history</h2><div class="controls"><input id="pkQ" placeholder="Filter team or date" aria-label="Filter history"></div><div class="scroll" style="max-height:480px"><table class="stack" id="pkHist"></table></div><h3>Record by team picked</h3><div class="scroll"><table class="stack" id="pkTeams"></table></div><p class="muted">Results arrive when Claude posts each night's official finals to this dashboard (the morning after the games). Picks are stored privately to your claude.ai account; nobody else, including the dashboard owner, can read them.</p></div></section>'''
a='<section id="data" hidden>'; assert a in s; s=s.replace(a,sec+a,1)
css='.pkgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px;margin-top:12px}.pkcard{border:1px solid var(--line);border-radius:12px;padding:12px;background:var(--p)}.pkrow{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px}.pkbtn{min-height:48px;border-radius:10px;border:1px solid var(--line);background:#0e1b2b;color:#edf4fb;font-weight:700;cursor:pointer;display:flex;align-items:center;justify-content:center;gap:8px}.pkbtn[aria-pressed=true]{background:var(--accent);color:#0b1523;border-color:var(--accent)}.pkbtn:disabled{cursor:not-allowed;opacity:.6}.pkbtn[aria-pressed=true]:disabled{opacity:1}.pkres{margin-top:8px;font-size:13px}.win{color:#7fe0a6}.loss{color:#ff9a9a}'
s=s.replace('</style>',css+'</style>',1)
js=r"""
{const seedSched=d.slate.filter(g=>g.v88).map(g=>({id:String(g.v88.game_id),date:d.schedule.date,away:g.away,home:g.home,start_utc:g.v88.start_utc}));
const seedRes={};(d.results||[]).forEach(r=>seedRes[String(r.id)]={id:String(r.id),date:r.date,away:r.away,home:r.home,away_score:r.away_score,home_score:r.home_score,period:r.period,winner:r.winner});
let db=null,uid=null,picks={},sched={},res={...seedRes},local=false,curDate=null;seedSched.forEach(g=>sched[g.id]=g);
const LS='nhl_pickem_v1';const loadLocal=()=>{try{return JSON.parse(localStorage.getItem(LS)||'{}')}catch(e){return{}}},saveLocal=()=>{try{localStorage.setItem(LS,JSON.stringify(picks))}catch(e){}};
const et=u=>new Date(u).toLocaleString('en-US',{timeZone:'America/New_York',hour:'numeric',minute:'2-digit'})+' ET';
const locked=g=>Date.now()>=Date.parse(g.start_utc);
const grade=pk=>{let r=res[pk.game_id];if(!r)return null;if(Date.parse(pk.picked_at)>=Date.parse(pk.start_utc))return'void';return pk.pick===r.winner?'W':'L'};
function render(){let dates=[...new Set(Object.values(sched).map(g=>g.date))].sort().reverse();let sel=$('pkDate');if(!curDate||!dates.includes(curDate))curDate=dates[0];sel.innerHTML=dates.map(x=>`<option ${x===curDate?'selected':''}>${esc(x)}</option>`).join('');
 let gs=Object.values(sched).filter(g=>g.date===curDate).sort((a,b)=>a.start_utc.localeCompare(b.start_utc));
 $('pkGames').innerHTML=gs.map(g=>{let pk=picks[g.id],lk=locked(g),r=res[g.id],gr=pk?grade(pk):null;return `<div class="pkcard"><div class="gametop"><span>${esc(et(g.start_utc))}</span><span>${r?'Final'+(r.period&&r.period!=='REG'?' ('+esc(r.period)+')':''):lk?'Locked':'Open'}</span></div><div class="pkrow">${[g.away,g.home].map((t,i)=>`<button class="pkbtn" data-pk="${esc(g.id)}" data-team="${esc(t)}" aria-pressed="${pk&&pk.pick===t}" ${lk?'disabled':''} aria-label="Pick ${esc(team(t)[0])}">${logo(t,true)}${esc(t)}${i?' (home)':''}</button>`).join('')}</div><div class="pkres">${r?`${esc(r.away)} ${esc(r.away_score)} – ${esc(r.home_score)} ${esc(r.home)} · `:''}${pk?(gr==='W'?'<b class="win">Your pick won</b>':gr==='L'?'<b class="loss">Your pick lost</b>':gr==='void'?'Pick made after puck drop · not counted':'Your pick: <b>'+esc(pk.pick)+'</b>'+(lk?' · awaiting final':'')):(lk?'<span class="muted">No pick made</span>':'<span class="muted">Tap a team to pick</span>')}</div></div>`}).join('')||'<div class="empty">No games loaded for this date.</div>';
 let all=Object.values(picks).map(pk=>({...pk,g:grade(pk)})),w=all.filter(x=>x.g==='W').length,l=all.filter(x=>x.g==='L').length,pend=all.filter(x=>x.g==null).length;
 let ord=all.filter(x=>x.g==='W'||x.g==='L').sort((a,b)=>b.start_utc.localeCompare(a.start_utc)),st=0,sk='';for(const x of ord){if(!sk)sk=x.g;if(x.g===sk)st++;else break}
 tiles('pkTiles',[[w+'–'+l,'Season record'],[w+l?pct(w/(w+l)):'—','Win rate'],[pend,'Awaiting result'],[st?sk+st:'—','Current streak']]);
 let q=$('pkQ').value.toUpperCase(),hist=all.filter(x=>`${x.date} ${x.away} ${x.home} ${x.pick}`.toUpperCase().includes(q)).sort((a,b)=>b.start_utc.localeCompare(a.start_utc));
 table('pkHist',['Date','Game','Your pick','Final','Winner','Result','Picked at'],hist.map(x=>{let r=res[x.game_id];return[x.date,x.away+' @ '+x.home,x.pick,r?r.away_score+' – '+r.home_score+(r.period&&r.period!=='REG'?' '+r.period:''):'—',r?r.winner:'Pending',x.g==='W'?'Win':x.g==='L'?'Loss':x.g==='void'?'Not counted':'Pending',new Date(x.picked_at).toLocaleString('en-US',{timeZone:'America/New_York',month:'short',day:'numeric',hour:'numeric',minute:'2-digit'})]}));
 let bt={};all.filter(x=>x.g==='W'||x.g==='L').forEach(x=>{bt[x.pick]=bt[x.pick]||[0,0];bt[x.pick][x.g==='W'?0:1]++});
 table('pkTeams',['Team','Picked','Wins','Losses','Win rate'],Object.entries(bt).sort((a,b)=>(b[1][0]+b[1][1])-(a[1][0]+a[1][1])).map(([t,[a,b]])=>[team(t)[0],a+b,a,b,pct(a/(a+b))]));}
$('pkDate').onchange=e=>{curDate=e.target.value;render()};$('pkQ').oninput=render;
$('pkGames').onclick=async e=>{let b=e.target.closest('[data-pk]');if(!b||b.disabled)return;let g=sched[b.dataset.pk];if(!g||locked(g)){$('pkStatus').textContent='That game has locked.';render();return}
 let pk={game_id:g.id,date:g.date,away:g.away,home:g.home,start_utc:g.start_utc,pick:b.dataset.team,picked_at:new Date().toISOString()},prev=picks[g.id];picks[g.id]=pk;render();
 if(db&&uid){try{await db.collection('data/users/'+uid).doc(g.id).set(pk);$('pkStatus').textContent='Saved to your account '+et(pk.picked_at)}catch(err){picks[g.id]=prev;if(!prev)delete picks[g.id];render();$('pkStatus').textContent='Could not save that pick: '+(err&&err.message||err)}}else{saveLocal();$('pkStatus').textContent='Saved in this browser only (sign in to claude.ai to keep picks across devices).'}};
render();
(async()=>{let timer=setTimeout(()=>{if(!db){local=true;picks={...loadLocal(),...picks};$('pkStatus').textContent='Account storage unavailable here; picks save in this browser only.';render()}},10000);
 try{db=await window.claude.use('db');const u=await window.claude.use('user');uid=u?await u.id():null}catch(e){db=null}
 if(!db||!uid){clearTimeout(timer);db=null;local=true;picks={...loadLocal(),...picks};$('pkStatus').textContent='Account storage unavailable here; picks save in this browser only.';render();return}
 db.collection('data/users/'+uid).onSnapshot(sn=>{clearTimeout(timer);let p={};(sn.docs||sn).forEach(doc=>{let v=doc.data?doc.data():doc;if(v&&v.game_id)p[v.game_id]=v});picks=p;$('pkStatus').textContent='Picks saved to your claude.ai account';render()},err=>{clearTimeout(timer);$('pkStatus').textContent='Could not load saved picks: '+(err&&err.message||err)});
 db.collection('schedule').onSnapshot(sn=>{(sn.docs||sn).forEach(doc=>{let v=doc.data?doc.data():doc;if(v&&v.id&&v.start_utc)sched[String(v.id)]={...v,id:String(v.id)}});render()},()=>{});
 db.collection('results').onSnapshot(sn=>{(sn.docs||sn).forEach(doc=>{let v=doc.data?doc.data():doc;if(v&&v.id&&v.winner)res[String(v.id)]={...v,id:String(v.id)}});render()},()=>{});
 setInterval(render,60000);})();}
"""
i=s.rindex('</script>'); s=s[:i]+js+s[i:]
open(p,'w').write(s); print(len(s))
