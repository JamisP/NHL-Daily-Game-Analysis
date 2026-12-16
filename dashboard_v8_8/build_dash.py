import sys,json,html
import pandas as pd
src,out=sys.argv[1],sys.argv[2]
s=open(src).read(); lines=s.split('\n')
pre='const d='; l=lines[10][len(pre):]; j,end=json.JSONDecoder().raw_decode(l); rest=l[end:]
fl=pd.read_csv('/mnt/project-files/models/v8_8/forecast_log_v8_8.csv')
tf=pd.read_csv('/mnt/project-files/models/v8_8/tonight_features_2026-11-30.csv')
for g in j['slate']:
    r=fl[(fl.away==g['away'])&(fl.home==g['home'])].iloc[0]
    g['F']=float(r.F_team_home); g['Fs']=float(r.F_starter_scenario_home)
    g['v88']={k:(None if pd.isna(v) else (v.item() if hasattr(v,'item') else v)) for k,v in r.items()}
hf=pd.read_csv('/tmp/nhl_v88_rerun/holdout_F.csv').set_index('id')
for h in j['holdout']:
    h['F']=float(hf.F_team[h['id']]) if h['id'] in hf.index else None
off=pd.read_csv('/mnt/project-files/analysis_2026-11-30/nhl_official_results_2026-27_through_2026-11-29.csv').set_index('game_id')
for r in j['results']:
    o=off.loc[r['id']]
    r['away_score']=int(o.away_score); r['home_score']=int(o.home_score); r['period']=o.last_period_type
    r['home_win']=int(o.home_win); r['winner']=r['home'] if o.home_win else r['away']
    if r['verification']!='official_NHL_game_summary': r['verification']='official_NHL_API_both_team_feeds'
fac=pd.read_csv('/mnt/project-files/analysis_2026-11-30/factor_results_2008_2026.csv')
reg=json.load(open('/mnt/project-files/models/v8_8/model_f_registry.json'))
j['v88']={'factors':fac.to_dict('records'),'same':reg['same_sample_holdout'],'coef':{k:dict(zip(v['features'],v['coef'])) for k,v in reg['models'].items()},'n_train':reg['models']['F_team']['n_train'],'created':reg['created_utc']}
j['warnings']=['Interactive snapshot, Nov 30, 2026. A–D are the archived v8.5 probabilities; F is the v8.8 challenger, locked 3:09 PM ET. All 429 results through Nov 29 are verified against official NHL data. MoneyPuck advanced stats end Nov 24. Starting goalies are from the 1:58 PM snapshot and conflict with a later Daily Faceoff read for CAR and PHI.']
j['preferred_model']='B'
lines[10]=pre+json.dumps(j,separators=(',',':'))+rest
s='\n'.join(lines)
R=[("names={A:'Original Poisson',B:'Expected goals',C:'Team goalie-adjusted',D:'Fitted challenger'}","names={A:'Original Poisson',B:'Expected goals',C:'Team goalie-adjusted',D:'Fitted challenger',F:'v8.8 factor challenger',Fs:'v8.8 + named starters (scenario)'}"),
('<option value="D">D · Fitted challenger</option></select>','<option value="D">D · Fitted challenger</option><option value="F">F · v8.8 factor challenger</option><option value="Fs">F · with named starters (scenario)</option></select>'),
("logo=(t,small=false)=>`<img class=\"logo ${small?'smalllogo':''}\" src=\"https://assets.nhle.com/logos/nhl/svg/${esc(t)}_dark.svg\" alt=\"${esc(t)} logo\" onerror=\"this.style.visibility='hidden'\">`",
 "logo=(t,small=false)=>`<span class=\"logo badge ${small?'smalllogo':''}\" style=\"background:linear-gradient(135deg,${team(t)[1]},${team(t)[2]})\" aria-hidden=\"true\">${esc(t)}</span>`"),
('<title>NHL Intelligence v8.7 Repair','<title>NHL Game Intelligence v8.8'),
('v8.7 Repair</span>','v8.8</span>'),
('NHL Game Intelligence v8.7 Repair ·','NHL Game Intelligence v8.8 ·'),
('<button id="updateDashboard" class="active">↻ Update Dashboard</button>','<button id="updateDashboard" class="active">↻ How to update</button>'),
("const r=await fetch('/api/update',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});const j=await r.json();if(!r.ok)throw new Error(j.error||'Update failed');location.reload()","throw new Error('This shared page is a snapshot and cannot fetch live data. Live one-click updates run in the local v8.7 launcher; or ask in the project thread for a refresh.')"),
("if(location.protocol==='file:'){$('updateStatus').textContent='Open with start.py / launcher to enable updates.';return}",""),
]
for a,b in R:
    assert a in s, a[:60]; s=s.replace(a,b)
# travel tab
old=s[s.index("else if(detailTab==='travel'){"):]; old=old[:old.index("}else if(detailTab==='news')")+1] if "}else if(detailTab==='news')" in old else old[:old.index("\n")]
new="""else if(detailTab==='travel'){let v=f&&f.v88;if(!v){b.innerHTML='<h3>Travel & rest</h3><div class="empty">No v8.8 schedule inputs for this game (start already passed).</div>';return}b.innerHTML=`<h3>Travel & rest</h3><p class="muted">From official NHL results through Nov 29. Distances use approximate metro coordinates between the team's previous game city and tonight's arena.</p><div class="scroll"><table id="travelTable"></table></div><p class="muted">Long-run effect (18 seasons): back-to-backs have a small, measurable cost; travel distance, time zones and extra rest days showed no measurable effect.</p>`;table('travelTable',['Team','Days of rest','Back-to-back','Travel to tonight (km)','Team stats through','Games with stats'],[[g.away,v.away_rest,v.away_rest===0?'Yes':'No',v.away_travel_km,v.advanced_stats_through,v.away_stats_games],[g.home,v.home_rest,v.home_rest===0?'Yes':'No',v.home_travel_km,v.advanced_stats_through,v.home_stats_games]]);}"""
s=s.replace(old,new) if old.startswith("else if(detailTab==='travel')") else s
assert "travelTable" in s
# history: add F column
a="table('historyTable',['Date','Matchup','Actual winner','A home','B home','C home','D home'],r.map(x=>[x.date,x.away+' @ '+x.home,x.y?x.home:x.away,...['A','B','C','D'].map(k=>pct(x[k]))]))"
assert a in s; s=s.replace(a,"table('historyTable',['Date','Matchup','Actual winner','A home','B home','C home','D home','F home'],r.map(x=>[x.date,x.away+' @ '+x.home,x.y?x.home:x.away,...['A','B','C','D','F'].map(k=>pct(x[k]))]))")
# performance panel
panel='<div class="panel"><h2>v8.8 Model F · 18-season factor test</h2><p class="muted" id="v88info"></p><div class="scroll"><table id="v88fac"></table></div><h3>Same games, Nov 13–24 (68 games)</h3><div class="scroll"><table id="v88same"></table></div><p class="muted">F trained only on games before Nov 13. 68 games is too few to rank models; F stays a challenger until about 150 locked prospective games.</p></div>'
a='<section id="performance" hidden>'; assert a in s; s=s.replace(a,a+panel)
js="""
{const v=d.v88;$('v88info').textContent=`Trained on ${v.n_train.toLocaleString()} games (2008-09 to Nov 24, 2026). Each season scored by a model trained only on earlier seasons. Gain = Brier improvement vs home-ice only, ×1000, 95% range.`;table('v88fac',['Factor','Brier 2015–26','Accuracy','Gain','95% range','Brier 2026–27'],v.factors.map(x=>[x.factor,x.brier_2015_25.toFixed(4),pct(x.acc_2015_25),x.gain_x1000.toFixed(1),x.ci_lo.toFixed(1)+' to '+x.ci_hi.toFixed(1),x.brier_2026.toFixed(4)]));table('v88same',['Model','Correct','Brier','Log loss'],Object.entries(v.same.scores).map(([k,x])=>[k,x.correct+'/'+x.n,x.brier.toFixed(4),x.log_loss.toFixed(4)]));}
"""
s=s.replace('</script>',js+'</script>',1) if s.count('</script>')==1 else s[:s.rindex('</script>')]+js+s[s.rindex('</script>'):]
css='.badge{display:inline-grid;place-items:center;border-radius:50%;color:#fff;font-weight:800;font-size:12px;letter-spacing:.5px;text-shadow:0 1px 2px #0008;border:2px solid #ffffff30}.smalllogo.badge{font-size:9px}'
s=s.replace('</style>',css+'</style>',1)
if not s.lower().startswith('<!doctype html>'): s='<!DOCTYPE html>'+s[len('<!doctype html>'):]
open(out,'w').write(s); print(len(s))
