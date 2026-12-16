import sys,json
import pandas as pd
src,out,stamp=sys.argv[1],sys.argv[2],sys.argv[3]
O='/mnt/project-files/odds/v1/output/'
r=pd.read_csv(O+f'nhl_odds_raw_{stamp}.csv'); n=pd.read_csv(O+f'nhl_odds_novig_{stamp}.csv')
BOOKS={'fanduel':'FanDuel','draftkings':'DraftKings','betmgm':'BetMGM','espnbet':'ESPN BET','ballybet':'Bally Bet','bovada':'Bovada','betrivers':'BetRivers','hardrockbet':'Hard Rock Bet','betonlineag':'BetOnline','lowvig':'LowVig'}
order=lambda b:(0 if b=='fanduel' else 1 if b=='draftkings' else 2, BOOKS.get(b,b))
imp=lambda a: 100/(100+a) if a>0 else -a/(-a+100)
odds={'retrieved_utc':r.retrieved_utc.min(),'books':BOOKS,'games':{}}
for (a,h),g in r.groupby(['away_abbr','home_abbr']):
    G={'h2h':[],'goal':[],'shots':[]}
    hh=g[g.market=='h2h']; nv=n[(n.away_abbr==a)&(n.home_abbr==h)&(n.market=='h2h')]
    home=hh.home.iloc[0]
    for b in sorted(hh.book.unique(),key=order):
        x=hh[hh.book==b]; y=nv[nv.book==b]
        ap=int(x[x.side!=home].american_price.iloc[0]); hp=int(x[x.side==home].american_price.iloc[0])
        G['h2h'].append(dict(book=b,away=ap,home=hp,home_nv=float(y[y.side==home].no_vig_prob.iloc[0]),overround=float(y.overround.iloc[0]),updated=x.book_last_update_utc.iloc[0]))
    gg=g[g.market=='player_goal_scorer_anytime']
    for p,x in gg.groupby('player'):
        G['goal'].append(dict(player=p,prices={b:int(v) for b,v in zip(x.book,x.american_price)}))
    ss=g[g.market=='player_shots_on_goal']; sn=n[(n.away_abbr==a)&(n.home_abbr==h)&(n.market=='player_shots_on_goal')]
    for (p,line),x in ss.groupby(['player','line']):
        rows={}
        for b,xb in x.groupby('book'):
            o=xb[xb.side=='Over'].american_price; u=xb[xb.side=='Under'].american_price
            yn=sn[(sn.player==p)&(sn.line==line)&(sn.book==b)&(sn.side=='Over')].no_vig_prob
            rows[b]=dict(over=int(o.iloc[0]) if len(o) else None,under=int(u.iloc[0]) if len(u) else None,over_nv=float(yn.iloc[0]) if len(yn) else None)
        G['shots'].append(dict(player=p,line=float(line),books=rows))
    odds['games'][f'{a}-{h}']=G
s=open(src).read()
js=r"""
{const O=%s;d.odds=O;const BK=b=>O.books[b]||b,am=x=>x==null?'—':(x>0?'+':'')+x,imp=a=>a==null?null:(a>0?100/(100+a):-a/(-a+100)),stampET=new Date(O.retrieved_utc).toLocaleString('en-US',{timeZone:'America/New_York',month:'short',day:'numeric',hour:'numeric',minute:'2-digit'})+' ET';
const mk=g=>O.games[key(g)];const fddk=G=>{let r=G.h2h.filter(x=>x.book==='fanduel'||x.book==='draftkings');return r.length?r.reduce((s,x)=>s+x.home_nv,0)/r.length:null};
const _rc=renderCards;renderCards=function(){_rc();document.querySelectorAll('.gamecard[data-game]').forEach(c=>{let G=O.games[c.dataset.game];let el=document.createElement('div');el.className='oddsline';if(G){let m=fddk(G);el.textContent=m==null?'Odds: no FanDuel/DraftKings line':`FD/DK no-vig: ${c.dataset.game.split('-')[0]} ${pct(1-m)} · ${c.dataset.game.split('-')[1]} ${pct(m)}`}else el.textContent='Odds: not pulled (game started)';c.appendChild(el)})};
const _rdb=renderDetailBody;renderDetailBody=function(g){_rdb(g);let b=$('detailBody'),G=mk(g);if(!b)return;
 if(detailTab==='overview'){let box=document.createElement('details');box.className='panel oddsbox';box.open=true;if(!G){box.innerHTML=`<summary><b>Odds comparison</b></summary><div class="empty">No odds pulled for this game (start passed before the ${esc(stampET)} pull).</div>`;b.appendChild(box);return}
  let f=forecast(g),mods=['A','B','C','D','F'].filter(k=>f&&Number.isFinite(f[k]));let m=fddk(G);
  box.innerHTML=`<summary><b>Odds comparison</b> · moneyline · pulled ${esc(stampET)}</summary><p class="muted">American prices as listed. No-vig = each book's two prices rescaled to sum to 100%%. FanDuel and DraftKings first. Prices move; this is one snapshot, not a recommendation.</p><div class="scroll"><table class="stack" id="oddsTable"></table></div><h3>Model vs market (home win %%)</h3><div class="scroll"><table class="stack" id="mvmTable"></table></div><p class="muted">Market = average FanDuel/DraftKings no-vig. Differences are descriptive only; models are unvalidated against closing lines.</p>`;b.appendChild(box);
  table('oddsTable',['Book',g.away+' price',g.home+' price',g.home+' no-vig','Hold','Book updated'],G.h2h.map(x=>[BK(x.book),am(x.away),am(x.home),pct(x.home_nv),pct(x.overround),new Date(x.updated).toLocaleTimeString('en-US',{timeZone:'America/New_York',hour:'numeric',minute:'2-digit'})+' ET']));
  table('mvmTable',['Model','Model home','FD/DK no-vig home','Model minus market'],mods.map(k=>[k+' · '+names[k],pct(f[k]),pct(m),m==null?'—':((f[k]-m)*100>0?'+':'')+((f[k]-m)*100).toFixed(1)+' pts']));}
 if(detailTab==='players'){let box=document.createElement('div');box.className='panel';if(!G){box.innerHTML='<h3>Sportsbook player prices</h3><div class="empty">No player prices pulled for this game.</div>';b.appendChild(box);return}
  let bk=[...new Set(G.goal.flatMap(x=>Object.keys(x.prices)).concat(G.shots.flatMap(x=>Object.keys(x.books))))].sort((a,c)=>(a==='fanduel'?0:a==='draftkings'?1:2)-(c==='fanduel'?0:c==='draftkings'?1:2)||BK(a).localeCompare(BK(c)));
  let pb=n=>d.players.find(p=>p.name===n);
  box.innerHTML=`<h3>Sportsbook player prices · pulled ${esc(stampET)}</h3><p class="muted">Anytime goal is a one-sided market, so no no-vig probability is shown; "raw implied" includes the book's margin. Shots no-vig uses each book's over/under pair. Model columns come from the player board (5v5 + 5v4 only, conditional on playing). Not betting advice.</p><div class="controls"><input id="propQuery" placeholder="Search player" aria-label="Search player prices"><select id="propMarket" aria-label="Market"><option value="goal">Anytime goal</option><option value="shots">Shots on goal</option></select></div><div class="scroll" style="max-height:520px"><table id="propTable"></table></div><p class="muted" id="propCount"></p>`;b.appendChild(box);
  const draw=()=>{let q=$('propQuery').value.toLowerCase(),mkt=$('propMarket').value;if(mkt==='goal'){let rows=G.goal.filter(x=>x.player.toLowerCase().includes(q)).map(x=>{let p=pb(x.player),fd=x.prices.fanduel,dk=x.prices.draftkings;return{x,p,sort:imp(fd??dk??Object.values(x.prices)[0])}}).sort((a,c)=>c.sort-a.sort);
     table('propTable',['Player','Team',...bk.map(BK),'FD raw implied','DK raw implied','Model goal P'],rows.map(({x,p})=>[x.player,p?p.team:'—',...bk.map(k=>am(x.prices[k])),pct(imp(x.prices.fanduel)),pct(imp(x.prices.draftkings)),p?pct(p.goal):'Not on board']));$('propCount').textContent=rows.length+' players'}
   else{let rows=G.shots.filter(x=>x.player.toLowerCase().includes(q)).sort((a,c)=>a.player.localeCompare(c.player)||a.line-c.line);
     table('propTable',['Player','Line',...bk.map(k=>BK(k)+' O/U'),'FD over no-vig','DK over no-vig','Model exp. shots','Model P(3+)'],rows.map(x=>{let p=pb(x.player),f=k=>x.books[k]?am(x.books[k].over)+' / '+am(x.books[k].under):'—';return[x.player,x.line,...bk.map(f),pct(x.books.fanduel?.over_nv),pct(x.books.draftkings?.over_nv),p?num(p.shots):'—',p&&x.line===2.5?pct(p.over25):'—']}));$('propCount').textContent=rows.length+' player lines'}};
  $('propQuery').oninput=draw;$('propMarket').onchange=draw;draw();}};
$('stamp').textContent+=` · Odds pulled ${stampET} (10 books)`;renderCards();renderDetail();}
""" % json.dumps(odds,separators=(',',':')).replace('<','\\u003c')
i=s.rindex('</script>'); s=s[:i]+js+s[i:]
css='.oddsline{margin-top:6px;font-size:12px;color:var(--muted)}.oddsbox{margin-top:14px}.oddsbox summary{cursor:pointer;padding:4px 0}'
s=s.replace('</style>',css+'</style>',1)
open(out,'w').write(s); print(len(s))
