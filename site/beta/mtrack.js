// Models vs the sportsbook market: renders d.market_track (models/market_track/summary.json, embedded daily by add_market_track.py)
(()=>{const el=document.getElementById('mtrack');if(!el)return;const S=d.market_track;
const e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#x27;'}[c]));
const f=(x,n)=>(+x).toFixed(n),sign=x=>(x>0?'+':'')+f(x,4),money=x=>(x>=0?'+$':'−$')+f(Math.abs(x),2);
const head=`<div class='rechead'><div><h2 id='mtTitle' style='margin:0'>Models vs the sportsbook market</h2><div class='muted'>Every locked forecast scored against the FanDuel/DraftKings no-vig line on the same games${S?' · updated '+e(S.generated_utc):''}</div></div></div>`;
if(!S||!(S.models||[]).length){el.innerHTML=head+"<p class='muted' style='margin:8px 0 0'>The market tracker has not been run for this snapshot.</p>";return}
const rows=S.models.map(m=>{const ci=m.brier_diff_ci95||[null,null],has=ci[0]!=null;const cis=has?`${sign(ci[0])} to ${sign(ci[1])}`:'too few games';
 const verdict=has&&ci[0]>0?'market better':ci[1]!=null&&ci[1]<0?'model better':'no clear difference yet';const pe=m.paper_edge3;
 return `<tr><td><strong>${e(m.model)}</strong><div class='muted' style='font-size:11px'>${m.games} games · ${e(m.first)} to ${e(m.last)}</div></td>`+
  `<td class='mtn'>${e(m.model_record)}<div class='muted'>market ${e(m.market_record)}</div></td>`+
  `<td class='mtn'>${f(m.brier_model,3)}<div class='muted'>market ${f(m.brier_mkt,3)}</div></td>`+
  `<td class='mtn'>${sign(m.brier_diff)}<div class='muted'>95% CI ${cis}</div><div class='mtv'>${verdict}</div></td>`+
  `<td class='mtn'>${f(m.logloss_model,3)}<div class='muted'>market ${f(m.logloss_mkt,3)}</div></td>`+
  `<td class='mtn'>${m.games_model_closer}–${m.games_mkt_closer}</td>`+
  `<td class='mtn'>${m.disagree_model_right}–${m.disagree_mkt_right}<div class='muted'>of ${m.disagreements}</div></td>`+
  `<td class='mtn'>${pe.wins}-${pe.bets-pe.wins}<div class='muted'>${money(pe.profit)} on $${pe.bets}</div></td>`+
  `<td class='mtn'>${e(m.locked_before_start)}<div class='muted'>before odds ${e(m.locked_before_odds)}</div></td></tr>`}).join('');
const main=S.models.find(m=>String(m.model).includes('main'))||S.models[0];
const cal=(main.calibration||[]).map(c=>`<tr><td>${e(c.bin)}</td><td class='mtn'>${c.n}</td><td class='mtn'>${f(c.predicted*100,1)}%</td><td class='mtn'>${f(c.actual*100,1)}%</td></tr>`).join('');
el.innerHTML=head+"<div class='scroll'><table class='rectbl'><thead><tr><th>Model</th><th>Picks right</th><th>Brier</th><th>Brier gap (model − market)</th><th>Log loss</th>"+
 "<th>Games closer (model–market)</th><th>When they disagree (model–market right)</th><th>Paper bets, edge ≥3%, $1 flat</th><th>Locked before puck drop</th></tr></thead>"+
 `<tbody>${rows}</tbody></table></div>`+
 `<details><summary class='muted'>Calibration · ${e(main.model)}</summary><div class='scroll'><table class='rectbl'><thead><tr><th>Favorite's chance</th><th>Games</th><th>Predicted</th><th>Actually won</th></tr></thead><tbody>${cal}</tbody></table></div></details>`+
 "<p class='muted' style='margin:8px 0 0'>How to read it: lower Brier and log loss are better; a negative Brier gap means the model beat the market. "+
 "The market line is the average no-vig moneyline probability at FanDuel and DraftKings from the last odds pull before puck drop (it includes overtime and shootouts), "+
 "a tough benchmark, since betting lines are among the most accurate public forecasts in sports (these are midday lines, not closing lines). The 95% interval comes from resampling games; while it spans zero, the gap is noise. "+
 "Paper bets put $1 on whichever side the model rates 3+ points above the market, at the better of the FanDuel/DraftKings prices. "+
 "Forecasts are timestamped and locked before puck drop and are never edited; the model never sees the odds. Method and files: models/market_track/.</p>"})();
