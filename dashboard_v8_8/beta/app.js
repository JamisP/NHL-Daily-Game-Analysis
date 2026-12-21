(()=>{
// ---------- Beta layer: Today, game verdicts, How the model works ----------
const $=id=>document.getElementById(id);
const BH=window.__bh||{replaceState:(a,b,u)=>location.replace(u)};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pc=(x,dg=0)=>x==null||!isFinite(x)?'—':(x*100).toFixed(dg)+'%';
const n2=(x,dg=2)=>x==null||!isFinite(x)?'—':(+x).toFixed(dg);
const sg=(x,dg=2)=>x==null||!isFinite(x)?'—':(x>0?'+':'')+(+x).toFixed(dg);
const logit=p=>Math.log(p/(1-p)), inv=x=>1/(1+Math.exp(-x));
const NAME=t=>team(t)[0], col=t=>team(t)[2]||'#8fb4d6';
const badge=(t,c='')=>logo(t).replace('class="logo badge ','class="logo badge '+c+' ');
const etTime=u=>new Date(u).toLocaleString('en-US',{timeZone:'America/New_York',hour:'numeric',minute:'2-digit'})+' ET';
const etDay=s=>new Date(s+'T12:00:00Z').toLocaleDateString('en-US',{weekday:'short',month:'short',day:'numeric',timeZone:'UTC'});
const list=a=>a.length<2?a.join(''):a.slice(0,-1).join(', ')+' and '+a[a.length-1];
const HOME=0.20;            // home-ice log-odds, about 55% for an even matchup (long-run NHL home win rate)
const COEF=(d.v88&&d.v88.coef&&d.v88.coef.F_team)||{};
const SD={rest:0.97,b2b:0.43,travel:1257}; // spread of the home-minus-away gaps across this season's locked slates
let sortBy='time',cur=null,howTab='score';

// ---------- team form from official results ----------
const TS={};
(d.results||[]).slice().sort((a,b)=>a.date.localeCompare(b.date)||a.id-b.id).forEach(r=>{
  [[r.away,r.away_score,r.home_score],[r.home,r.home_score,r.away_score]].forEach(([t,gf,ga])=>{
    const s=TS[t]??={w:0,l:0,o:0,gf:0,ga:0,gp:0,log:[]};
    const res=r.winner===t?'W':(r.period&&r.period!=='REG'?'OTL':'L');
    s.gp++;s.gf+=gf;s.ga+=ga;s[res==='W'?'w':res==='L'?'l':'o']++;s.log.push({res,gf,ga,date:r.date});
  });
});
const rec=t=>{const s=TS[t];return s?`${s.w}-${s.l}-${s.o}`:''};
const gd=t=>{const s=TS[t];return s&&s.gp?(s.gf-s.ga)/s.gp:null};
const lastN=(t,k)=>{const s=TS[t];if(!s)return null;const L=s.log.slice(-k);return {w:L.filter(x=>x.res==='W').length,l:L.filter(x=>x.res==='L').length,o:L.filter(x=>x.res==='OTL').length,gf:L.reduce((a,x)=>a+x.gf,0)/L.length,ga:L.reduce((a,x)=>a+x.ga,0)/L.length,str:L.map(x=>x.res==='OTL'?'O':x.res).join(' ')}};
const result=g=>(d.results||[]).find(r=>r.date===d.schedule.date&&r.away===g.away&&r.home===g.home);

// ---------- per-game model numbers ----------
const mk=g=>{const O=d.odds;if(!O||!O.games)return null;const G=O.games[key(g)];if(!G)return null;const r=G.h2h.filter(x=>x.book==='fanduel'||x.book==='draftkings');return r.length?r.reduce((s,x)=>s+x.home_nv,0)/r.length:null};
const F9=g=>((d.f89||{}).games||{})[key(g)]||null;
function model(g){
  const f=forecast(g), f9=F9(g); if(!f||!f9||!isFinite(f.F))return null;
  const v=f.v88||{}, p=f9.p, pt=f9.pt;
  const dr=(v.home_rest??0)-(v.away_rest??0), db=((v.home_rest===0)?1:0)-((v.away_rest===0)?1:0), dt=(v.home_travel_km??0)-(v.away_travel_km??0);
  const sched=(COEF.rest_d||0)*dr/SD.rest+(COEF.b2b_d||0)*db/SD.b2b+(COEF.travel_km_d||0)*dt/SD.travel;
  const why={'Team strength':logit(f.F)-HOME-sched,'Recent goal scoring':logit(pt)-logit(f.F),'Starting goalies':logit(p)-logit(pt),'Rest & travel':sched,'Home ice':HOME};
  return {g,f,v,p,pt,why,m:mk(g),goalies:f.goalieDetails||g.goalies.map(x=>({name:x[0],status:x[1]}))};
}
const fav=M=>M.p>=.5?{t:M.g.home,p:M.p,o:M.g.away,home:1}:{t:M.g.away,p:1-M.p,o:M.g.home,home:0};
const label=p=>p>=.62?{t:'Strong favorite',c:'strong'}:p>=.55?{t:'Lean',c:'lean'}:{t:'Toss-up',c:''};
const top=(M,k)=>Object.entries(M.why).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1])).slice(0,k);
const started=g=>{const f=forecast(g);const u=f&&f.v88&&f.v88.start_utc;return g.started||(u&&Date.now()>=Date.parse(u))};
const startU=g=>{const f=forecast(g);return f&&f.v88&&f.v88.start_utc};
const gap=M=>M.m==null?null:M.p-M.m;
const swing=M=>Math.abs(M.p-M.pt);
const conf=s=>String(s).toLowerCase()==='confirmed';
const GAMES=()=>d.schedule.games.map(model).filter(Boolean);

// ---------- routing ----------
const VIEWS=['today','game','players','pickem','how'];
const gid=g=>'game-'+key(g).toLowerCase();
function show(v){
  VIEWS.forEach(s=>$(s).hidden=s!==v);
  document.querySelectorAll('.bnav button').forEach(b=>b.classList.toggle('active',b.dataset.v===v||(v==='game'&&b.dataset.v==='today')));
  if(v==='how')renderHowTab();
}
function go(v){show(v);BH.replaceState(null,'','#'+(v==='how'?'how-'+howTab:v));scrollTo({top:0})}
function route(){
  let h=location.hash.slice(1)||'today';
  if(h.startsWith('game-')){const g=d.schedule.games.find(x=>gid(x)===h);if(g){openGame(key(g),false);return}h='today'}
  if(h.startsWith('how-')){howTab=h.slice(4);h='how'}
  show(VIEWS.includes(h)?h:'today');
}
function renderHowTab(){
  if(!document.querySelector(`[data-hp="${howTab}"]`))howTab='score';
  document.querySelectorAll('[data-hp]').forEach(p=>p.hidden=p.dataset.hp!==howTab);
  document.querySelectorAll('[data-how]').forEach(b=>{b.classList.toggle('active',b.dataset.how===howTab);b.setAttribute('aria-pressed',b.dataset.how===howTab)});
}

// ---------- scorecard (read from the locked-forecast market table) ----------
function marketRows(){
  return [...document.querySelectorAll('#mtrack tbody tr')].map(tr=>{
    const td=[...tr.children], main=i=>td[i]?(td[i].childNodes[0]||{}).textContent||'':'', sub=i=>td[i]?((td[i].querySelector('.muted')||{}).textContent||''):'';
    return {name:(td[0].querySelector('strong')||td[0]).textContent.trim(),span:sub(0),pr:main(1).trim(),prM:sub(1).replace('market','').trim(),br:main(2).trim(),brM:sub(2).replace('market','').trim(),gap:main(3).trim(),ci:sub(3).replace('95% CI','').trim(),gv:((td[3]&&td[3].querySelector('.mtv'))||{}).textContent||'',locked:main(8).trim()};
  });
}
function renderScore(){
  const R=marketRows(), M=R.find(r=>/main/i.test(r.name))||R[0], L=R.find(r=>/8\.8/.test(r.name));
  if(!M){$('score').innerHTML='<p class="muted">The market scorecard is not available in this snapshot.</p>';return}
  const row=(l,a,b)=>`<span>${l}</span><b>${esc(a)}</b><b style="font-size:20px;opacity:.75">${esc(b)}</b>`;
  const lo=+M.ci.split(' to ')[0], hi=+M.ci.split(' to ')[1], close=lo<0&&hi>0;
  $('score').innerHTML=`<div class="score"><span class="h">${esc(M.span)}</span><span class="h">Our model (v8.9)</span><span class="h">Betting market</span>
  ${row('Picks right',M.pr.replace('-','–'),M.prM.replace('-','–'))}
  ${row('<abbr title="Brier score: 0.25 is a coin flip, lower is better">Accuracy score</abbr> (lower is better)',M.br,M.brM)}
  ${L?row(`Longer record, v8.8 <span class="muted">(${esc(L.span.split(' · ')[0])})</span>`,L.pr.replace('-','–'),L.prM.replace('-','–')):''}</div>
  <div class="verdict">${close?`<b>Too close to call so far.</b> The model and the FanDuel/DraftKings no-vig line are within the margin of error (accuracy gap ${esc(M.gap)}, 95% range ${esc(M.ci)}).`:hi<0?'<b>The model is ahead of the market</b> beyond the margin of error.':'<b>The market is ahead of the model</b> beyond the margin of error.'}</div>
  <p class="muted" style="margin:8px 0 0">Every forecast is timestamped and locked before puck drop and never edited (${esc(M.locked)} locked in time); the model never sees the odds. The market line is the last midday odds pull, not the closing line.</p>`;
}

// ---------- Today ----------
function renderToday(){
  const Ms=GAMES(), n=d.schedule.games.length;
  $('slateTitle').textContent=`${etDay(d.schedule.date)} · ${n} games`;
  $('slateSub').textContent=`Forecasts as of ${new Date(d.stamp).toLocaleString('en-US',{timeZone:'America/New_York',month:'short',day:'numeric',hour:'numeric',minute:'2-digit'})} ET`;
  renderGlance(Ms); renderScore(); renderCards(); renderStarters(Ms); renderFactors();
}
function renderGlance(Ms){
  const out=[];
  if(!Ms.length){$('glance').innerHTML='<li>No forecasts in this snapshot.</li>';return}
  const fs=Ms.map(M=>[M,fav(M)]).sort((a,b)=>b[1].p-a[1].p);
  const [M1,f1]=fs[0]; out.push(`Most confident pick: <b>${esc(f1.t)}</b> ${f1.home?'vs':'at'} ${esc(f1.o)}, ${pc(f1.p)}.`);
  const cl=fs[fs.length-1]; out.push(`Closest game: <b>${esc(cl[0].g.away)} at ${esc(cl[0].g.home)}</b>, ${pc(cl[1].p)} for ${esc(cl[1].t)}.`);
  const gp=Ms.filter(M=>gap(M)!=null).sort((a,b)=>Math.abs(gap(b))-Math.abs(gap(a)))[0];
  if(gp){const x=gap(gp),t=x>=0?gp.g.home:gp.g.away;out.push(Math.abs(x)>=.03?`Biggest gap with the betting market: our model is <b>${Math.round(Math.abs(x)*100)} points higher on ${esc(t)}</b> (${esc(gp.g.away)} at ${esc(gp.g.home)}).`:`Our model and the betting market agree within 3 points on every game.`)}
  const all=Ms.flatMap(M=>M.goalies), c=all.filter(x=>conf(x.status)).length;
  out.push(`Goalie watch: <b>${c} of ${all.length}</b> starting goalies confirmed when the forecast was made.`);
  const P=(d.betplan||{}).plan; if(P)out.push(`Paper bet plan: ${P.pass||!(P.picks||[]).length?'<b>pass today</b>, no side cleared the 3-point edge rule':`<b>${P.picks.length} bet${P.picks.length>1?'s':''}</b>`}. <button class="link" data-v2="pickem">See the plan</button>`);
  $('glance').innerHTML=out.map(x=>`<li>${x}</li>`).join('');
  $('glance').querySelectorAll('[data-v2]').forEach(b=>b.addEventListener('click',()=>go(b.dataset.v2)));
  const W=d.warnings||[]; $('notes').innerHTML=W.length?`<details class="notes"><summary class="muted">Notes on this slate (${W.length})</summary><ul class="glance">${W.map(w=>`<li class="muted">${esc(w)}</li>`).join('')}</ul></details>`:'';
}
function card(M){
  const g=M.g,f=fav(M),L=label(f.p),why=top(M,3),mx=Math.max(.15,...why.map(x=>Math.abs(x[1]))),x=gap(M),R=result(g);
  const tags=[`<span class="lbl ${L.c}">${L.t}</span>`];
  if(x!=null&&Math.abs(x)>=.03)tags.push(`<span class="lbl gap">Model ${Math.round(Math.abs(x)*100)} pts higher on ${esc(x>=0?g.home:g.away)} than market</span>`);
  else if(x!=null)tags.push('<span class="lbl">Market agrees</span>'); else tags.push('<span class="lbl">No line</span>');
  if(R){const ok=(R.winner===g.home)===(M.p>=.5);tags.push(`<span class="lbl ${ok?'':'gap'}">${ok?'Pick right':'Pick wrong'} · ${R.away_score}–${R.home_score}</span>`)}
  const gn=i=>{const x=M.goalies[i];return x?`${esc(String(x.name).split(' ').slice(-1)[0])}${conf(x.status)?'':' ?'}`:''};
  return `<button class="card${L.c?'':' quiet'}" data-g="${esc(key(g))}" aria-label="Open ${esc(g.away)} at ${esc(g.home)}">
  <div class="ctop"><span>${startU(g)?esc(etTime(startU(g))):esc(g.time)}</span><span>${tags.join(' ')}</span></div>
  <div class="teams"><span class="tm">${badge(g.away,'sm')}<span>${esc(g.away)} <small>${gn(0)}</small></span></span><span class="muted">at</span><span class="tm r"><span>${esc(g.home)} <small>${gn(1)}</small></span>${badge(g.home,'sm')}</span></div>
  <div class="teams"><span class="big" style="opacity:${M.p<.5?1:.55}">${pc(1-M.p)}</span><span class="muted">${esc(rec(g.away))} · ${esc(rec(g.home))}</span><span class="big" style="text-align:right;opacity:${M.p>=.5?1:.55}">${pc(M.p)}</span></div>
  <div class="probbar"><span style="width:${(1-M.p)*100}%;background:${col(g.away)}"></span><span style="flex:1;background:${col(g.home)}"></span></div>
  <div class="muted" style="margin-top:2px">Why the model leans</div>
  <div class="mini">${why.map(([k,v])=>{const t=v>=0?g.home:g.away;return `<span>${esc(k)}</span><span class="t"><i style="width:${Math.abs(v)/mx*100}%;background:${col(t)}"></i></span><span style="text-align:right">${esc(t)}</span>`}).join('')}</div>
  </button>`;
}
function renderCards(){
  let Ms=GAMES();
  if(sortBy==='conf')Ms.sort((a,b)=>fav(b).p-fav(a).p);
  if(sortBy==='gap')Ms.sort((a,b)=>Math.abs(gap(b)??0)-Math.abs(gap(a)??0));
  $('cards').innerHTML=Ms.length?Ms.map(card).join(''):'<p class="muted">No forecasts in this snapshot.</p>';
  $('cards').querySelectorAll('[data-g]').forEach(b=>b.addEventListener('click',()=>openGame(b.dataset.g,true)));
}
function renderStarters(Ms){
  const st=s=>`<span class="status ${conf(s)?'confirmed':String(s).toLowerCase()==='likely'?'likely':''}">${esc(s)}</span>`;
  const rows=Ms.slice().sort((a,b)=>swing(b)-swing(a)).map(M=>{const g=M.g,G=M.goalies,on=swing(M)>=.005,t=M.p>=M.pt?g.home:g.away;
    return `<div class="srow"><span class="tm">${badge(g.away,'sm')}${badge(g.home,'sm')}</span><div><b>${esc(G[0]?.name||'?')}</b> ${st(G[0]?.status||'')} vs <b>${esc(G[1]?.name||'?')}</b> ${st(G[1]?.status||'')}<div class="muted">${esc(g.away)} at ${esc(g.home)} · ${on?`if a confirmed starter sits, ${esc(t)} falls back to`:'no confirmed starter changes the forecast yet'}</div></div><div style="text-align:right">${on?`<span class="delta">${pc(t===g.home?M.p:1-M.p)} → ${pc(t===g.home?M.pt:1-M.pt)}</span><div class="muted">${esc(t)} win chance</div>`:`<span class="delta">${esc(g.home)} ${pc(M.p)}</span><div class="muted">team-average goalies</div>`}</div></div>`});
  $('starters').innerHTML=rows.join('');
}
function renderFactors(){
  const NM={xg5_share:'Shot quality share, 5-on-5',xg5_share_l5:'Shot quality, last 5 games',xgd_pg:'Expected-goal differential',gd_pg:'Goal differential',pp_xg_pg:'Power play',pk_xga_pg:'Penalty kill',special_teams_net:'Special teams overall',fo_share:'Faceoffs',team_gsax_pg:'Team goaltending',starter_gsax60:'Starting goalie',rest:'Days of rest',b2b:'Back-to-backs',games_7d:'Games in last 7 days',travel_km:'Travel distance',tz:'Time zones crossed'};
  const F=((d.v88||{}).factors||[]).filter(f=>NM[f.factor]).sort((a,b)=>b.gain_x1000-a.gain_x1000), mx=F.length?F[0].gain_x1000:1;
  const word=f=>f.ci_hi<=0?'No help':f.gain_x1000>=mx*.5?'Helps a lot':f.gain_x1000>=mx*.2?'Helps some':f.ci_lo>0?'Helps a little':'Barely registers';
  const combo=((d.v88||{}).factors||[]).find(f=>/^all/.test(f.factor));
  $('factors').innerHTML=`<div class="hbar">${F.map(f=>`<span>${esc(NM[f.factor])}</span><span class="t"><i style="width:${Math.max(1,f.gain_x1000/mx*100)}%"></i></span><span class="muted" style="text-align:right">${word(f)}</span>`).join('')}</div>
  <p class="muted" style="margin:10px 0 0">Shot quality and goal differential carry most of the signal; special teams and the starting goalie add a little. Rest, travel and time zones barely register. ${combo?`All ${F.length} together beat home ice alone by ${n2(combo.gain_x1000,1)} accuracy points (×1000), a bit more than the best single input.`:''}</p>`;
}

// ---------- Game page ----------
function reasonText(k,M,t){
  const g=M.g,o=t===g.home?g.away:g.home,home=t===g.home,v=M.v,G=M.goalies,me=G[home?1:0]||{},op=G[home?0:1]||{};
  const a=lastN(t,10),b=lastN(o,10);
  switch(k){
    case 'Team strength':return `${t} has been the stronger team: ${rec(t)} with a ${sg(gd(t))} goal difference per game, against ${rec(o)} and ${sg(gd(o))} for ${o}. The model's strength inputs are 5-on-5 shot quality, expected-goal and goal differential, and special teams.`;
    case 'Recent goal scoring':return a&&b?`${t} has scored ${n2(a.gf,1)} and allowed ${n2(a.ga,1)} a game over its last 10, against ${n2(b.gf,1)} and ${n2(b.ga,1)} for ${o}. The v8.9 model adds a smoothed scoring rate on top of shot quality.`:`The v8.9 smoothed scoring rate favors ${t}.`;
    case 'Starting goalies':return conf(me.status)&&me.rate!=null?`${me.name} is confirmed for ${t}, saving ${sg(me.rate)} goals above expected per 60 minutes (shrunk toward average)${op.name?`; ${o} has ${op.name} (${String(op.status).toLowerCase()}${op.rate!=null?`, ${sg(op.rate)}`:''})`:''}.`:`${o}'s confirmed starter ${op.name||''} rates below that team's usual goaltending${op.rate!=null?` (${sg(op.rate)} goals saved above expected per 60)`:''}, which helps ${t}.`;
    case 'Rest & travel':{const rt=home?v.home_rest:v.away_rest,ro=home?v.away_rest:v.home_rest,kt=home?v.home_travel_km:v.away_travel_km,ko=home?v.away_travel_km:v.home_travel_km;
      return ro===0&&rt!==0?`${o} is on the second night of a back-to-back, while ${t} had ${rt} day${rt===1?'':'s'} off.`:`${t} had ${rt} day${rt===1?'':'s'} off to ${o}'s ${ro}, and travelled ${Math.round(kt||0).toLocaleString()} km to ${o}'s ${Math.round(ko||0).toLocaleString()} km since their last games.`}
    case 'Home ice':return `${g.home} plays at home. Over past seasons NHL home teams have won about 54% of games, worth roughly 5 points to any home side.`;
  }
  return `${k} favors ${t}.`;
}
function verdict(M){
  const g=M.g,f=fav(M),F=f.t,O=f.o,p=f.p;
  const strength=p>=.62?'a clear favorite by hockey standards':p>=.55?'a modest favorite':'a slight favorite in what is close to a coin flip';
  const pro=Object.entries(M.why).filter(([k,v])=>(v>=0)===(F===g.home)&&Math.abs(v)>=.005).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1]));
  const con=Object.entries(M.why).filter(([k,v])=>(v>=0)!==(F===g.home)&&Math.abs(v)>=.005).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1]));
  const mF=M.m==null?null:(F===g.home?M.m:1-M.m);
  const mkt=mF==null?'There was no betting line for this game.':Math.abs(p-mF)>=.03?`The betting market has ${F} at ${pc(mF)}, so our model is ${Math.round(Math.abs(p-mF)*100)} points ${p>mF?'higher':'lower'}.`:`The betting market agrees, at ${pc(mF)}.`;
  const G=M.goalies, gl=`In goal: ${G[0]?.name||'unknown'} (${String(G[0]?.status||'').toLowerCase()}) for ${g.away}, ${G[1]?.name||'unknown'} (${String(G[1]?.status||'').toLowerCase()}) for ${g.home}.`;
  const sw=swing(M)>=.01?` If a confirmed starter sat, the model would fall back to team-average goaltending and ${g.home} would be at ${pc(M.pt)}.`:'';
  const R=result(g), res=R?` Result: ${R.winner} won ${Math.max(R.away_score,R.home_score)}–${Math.min(R.away_score,R.home_score)}${R.period&&R.period!=='REG'?' in '+R.period:''}, so the pick was ${(R.winner===g.home)===(M.p>=.5)?'right':'wrong'}.`:'';
  const counter=con.length&&Math.abs(con[0][1])>=.03?` ${O}'s best counter is ${con[0][0].toLowerCase()}.`:'';
  return {F,O,p,pro,con,text:`Our model makes ${F} ${strength} ${f.home?'at home against':'at'} ${O}, winning about ${pc(p)} of the time. ${mkt} Most of the edge comes from ${list(pro.slice(0,3).map(x=>x[0].toLowerCase()))}.${counter} ${gl}${sw}${res}`};
}
function openGame(k,push){
  const g=d.schedule.games.find(x=>key(x)===k);if(!g)return;
  cur=k; selected=k; detailTab='overview';
  if(push!==false)BH.replaceState(null,'','#'+gid(g));
  show('game'); renderGame(); try{renderDetail()}catch(e){}
  if(push)scrollTo({top:0});
}
function renderGame(){
  const g=d.schedule.games.find(x=>key(x)===cur), M=g&&model(g);
  if(!M){$('gameBody').innerHTML='<div class="panel"><p class="muted">No forecast for this game in this snapshot.</p></div>';return}
  const V=verdict(M),L=label(V.p),mxp=Math.max(.15,...V.pro.slice(0,3).map(x=>Math.abs(x[1])));
  const w=Object.entries(M.why),mx=Math.max(.15,...w.map(x=>Math.abs(x[1])));
  const crest=(t,i)=>{const s=lastN(t,5);return `<div class="crest">${badge(t,'big')}<strong>${pc(i?M.p:1-M.p)}</strong><span>${esc(NAME(t))} ${esc(rec(t))}</span><span class="form">${s?'Last 5: '+esc(s.str):''}</span></div>`};
  const reasons=V.pro.slice(0,3).map(([k,v],i)=>`<div class="reason"><div class="n">Reason ${i+1} · ${Math.abs(v)>=.25?'Big edge':Math.abs(v)>=.1?'Clear edge':Math.abs(v)>=.04?'Small edge':'Slight edge'}</div><h3>${esc(k)}</h3><div class="push"><i style="width:${Math.abs(v)/mxp*100}%;background:${col(V.F)}"></i></div><div style="font-size:14px">${esc(reasonText(k,M,V.F))}</div></div>`).join('');
  $('gameBody').innerHTML=`<div class="hero" style="--away:${team(g.away)[1]};--home:${team(g.home)[1]}"><div class="h2h">${crest(g.away,0)}<div class="muted" style="color:#d3e2ef">at<br>${esc(etDay(d.schedule.date))}<br>${startU(g)?esc(etTime(startU(g))):esc(g.time)}</div>${crest(g.home,1)}</div></div>
  <div class="panel"><div class="sectionhead"><h2>Verdict: ${esc(V.F)} ${pc(V.p)}</h2><span class="lbl ${L.c}">${L.t}</span></div>
  <p class="vtext">${esc(V.text)}</p>
  <h3 style="margin-top:16px">Top ${Math.min(3,V.pro.length)} reasons ${esc(V.F)} could win</h3><div class="reasons">${reasons}</div>
  ${V.con.length?`<p class="muted" style="margin:0"><b style="color:var(--ink)">${esc(V.O)}'s case:</b> ${esc(reasonText(V.con[0][0],M,V.O))}</p>`:''}
  <details style="margin-top:12px"><summary class="muted" style="cursor:pointer">All five pushes on the forecast</summary><p class="muted">Each bar pushes toward ${esc(g.home)} (right) or ${esc(g.away)} (left). The split is approximate: home ice, rest and travel and goalies are worked out from the model's own numbers, and team strength is what is left.</p><div class="why">${w.map(([k,v])=>`<span>${esc(k)}</span><span class="track"><span class="mid"></span><i style="${v>=0?`left:50%;width:${v/mx*50}%`:`right:50%;width:${-v/mx*50}%`};background:${col(v>=0?g.home:g.away)}"></i></span><span style="text-align:right">${esc(v>=0?g.home:g.away)} ${Math.abs(v).toFixed(2)}</span>`).join('')}</div></details>
  <p class="muted" style="margin:8px 0 0">Records are from official NHL results through ${esc(d.last)}. Our model is v8.9; not betting advice.</p></div>
  <h2 style="margin-top:20px">Game details</h2>`;
}

// ---------- start ----------
document.querySelectorAll('.bnav button').forEach(b=>b.addEventListener('click',()=>go(b.dataset.v)));
document.querySelectorAll('[data-go]').forEach(b=>b.addEventListener('click',()=>{const[v,s]=b.dataset.go.split(':');if(s)howTab=s;go(v)}));
document.querySelectorAll('[data-how]').forEach(b=>b.addEventListener('click',()=>{howTab=b.dataset.how;renderHowTab();BH.replaceState(null,'','#how-'+howTab)}));
$('backBtn').addEventListener('click',()=>go('today'));
$('sortSel').addEventListener('change',e=>{sortBy=e.target.value;renderCards()});
const unc=GAMES().flatMap(M=>M.goalies).filter(x=>!conf(x.status)).length;
$('chips').insertAdjacentHTML('beforeend',['Main model v8.9','Market: FanDuel/DraftKings no-vig'].map(c=>`<span class="chip">${esc(c)}</span>`).join('')+(unc?`<span class="chip alert">${unc} starting goalie${unc>1?'s':''} not confirmed</span>`:''));
renderToday(); addEventListener('hashchange',route); route();
addEventListener('claude:export',e=>{try{e.detail.setRows('#cards',GAMES().map(M=>{const f=fav(M);return {Date:d.schedule.date,Game:`${M.g.away} at ${M.g.home}`,Favorite:f.t,'Win chance':pc(f.p,1),'Market (no-vig)':M.m==null?'':pc(f.home?M.m:1-M.m,1),'Away goalie':`${M.goalies[0]?.name||''} (${M.goalies[0]?.status||''})`,'Home goalie':`${M.goalies[1]?.name||''} (${M.goalies[1]?.status||''})`,'Top reasons':top(M,3).map(([k,v])=>`${k} (${v>=0?M.g.home:M.g.away})`).join('; ')}}))}catch(err){}});
})();
