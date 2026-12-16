"""NHL Intelligence v8.5 experimental engine. Rebuild offline from dated inputs.
Run python build.py after installing requirements. All forecasts home-win probabilities.
"""
import pandas as pd, numpy as np, json, math, pathlib, datetime as dt, sys
from scipy.stats import skellam, poisson
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
R=pathlib.Path(__file__).resolve().parent; D=R/'data'

def load():
 s=pd.read_csv(D/'skater_games.csv.gz'); g=pd.read_csv(D/'goalie_games.csv.gz'); t=pd.read_csv(D/'teams.csv'); hist=pd.read_csv(D/'history.csv',dtype={'id':int}); audit=pd.read_csv(D/'audit.csv'); sched=json.loads((D/'schedule.json').read_text()); return s,g,t,hist,audit,sched

def pwin(a,h):return float(skellam.sf(0,h,a)+.5*skellam.pmf(0,h,a))
def sm(x,prior=3,k=5): return (sum(x)+k*prior)/(len(x)+k)
def logit(p):return math.log(np.clip(p,1e-6,1-1e-6)/(1-np.clip(p,1e-6,1-1e-6)))
def main():
 s,g,t,hist,audit,sched=load(); s['date']=pd.to_datetime(s.gameDate.astype(str)); g['date']=pd.to_datetime(g.gameDate.astype(str)); hist['date']=pd.to_datetime(hist.date); a=s[s.situation=='all']; team=a.groupby(['gameId','date','playerTeam','opposingTeam','home_or_away'],as_index=False)[['I_F_xGoals','I_F_goals']].sum().rename(columns={'I_F_xGoals':'xf','I_F_goals':'gf'}); pp=s[s.situation=='5on4'].groupby(['gameId','playerTeam']).I_F_xGoals.sum(); team['pp']=[pp.get((i,j),0) for i,j in zip(team.gameId,team.playerTeam)]; opp=team[['gameId','playerTeam','xf','gf','pp']].rename(columns={'playerTeam':'opposingTeam','xf':'xa','gf':'ga','pp':'pk'}); team=team.merge(opp,on=['gameId','opposingTeam'],validate='one_to_one'); gg=g[g.situation=='all'].copy();gg['gsax']=gg.xGoals-gg.goals; tg=gg.groupby(['gameId','playerTeam'],as_index=False)[['gsax','icetime']].sum();team=team.merge(tg,on=['gameId','playerTeam'],validate='one_to_one'); team=team.sort_values(['date','gameId']); by={k:v for k,v in team.groupby('playerTeam')}; gb={k:v for k,v in gg.sort_values('date').groupby(['playerTeam','name'])};
 # v8.4 baseline uses exact original goal history with shootout deciders removed.
 hx=pd.concat([hist.rename(columns={'away':'team','ag':'gf','hg':'ga'})[['date','team','gf','ga']],hist.rename(columns={'home':'team','hg':'gf','ag':'ga'})[['date','team','gf','ga']]])
 hb={k:v for k,v in hx.groupby('team')}
 def goalie_rate(q):
  if len(q)==0:return 0.
  return float(.7*q.gsax.sum()/(q.icetime.sum()/3600+8)+.3*q.tail(5).gsax.sum()/(q.tail(5).icetime.sum()/3600+5))
 def features(away,home,day,starters=None):
  q=[by[k][by[k].date<day] for k in [away,home]]; h=[hb[k][hb[k].date<day] for k in [away,home]]; af,aa=sm(h[0].gf),sm(h[0].ga);hf,ha=sm(h[1].gf),sm(h[1].ga);am,hm=(af+ha)/2,(hf+aa)/2; A=pwin(am,hm)
  def xrate(v,col):return .7*sm(v[col])+ .3*sm(v.tail(10)[col])
  xam=(xrate(q[0],'xf')+xrate(q[1],'xa'))/2; xhm=(xrate(q[1],'xf')+xrate(q[0],'xa'))/2; B=pwin(xam,xhm)
  gr=[goalie_rate(v) for v in q]; cr=[max(.25,xam-gr[1]),max(.25,xhm-gr[0])]; C=pwin(*cr)
  rest=[int(len(v)>0 and (day-v.date.max()).days==1) for v in q]; special=(sm(q[1].pp,.5)-sm(q[1].pk,.5))-(sm(q[0].pp,.5)-sm(q[0].pk,.5)); F=[logit(A),logit(B),gr[1]-gr[0],rest[0]-rest[1],special]
  scenario=None; details=[]
  if starters:
   r=gr.copy(); applied=0
   for i,(name,status,stamp) in enumerate(starters):
    k=[away,home][i]; v=gb.get((k,name));v=None if v is None else v[v.date<day]; rate=None if v is None or len(v)==0 else goalie_rate(v)
    if status=='Confirmed' and rate is not None:r[i]=rate;applied+=1
    details.append(dict(name=name,status=status,stamp=stamp,rate=rate,teamRate=gr[i],applied=status=='Confirmed' and rate is not None))
   if applied:scenario=pwin(max(.25,xam-r[1]),max(.25,xhm-r[0]))
  return dict(A=A,B=B,C=C,F=F,am=am,hm=hm,xam=xam,xhm=xhm,scenario=scenario,goalies=details,counts=[len(v) for v in q])
 rows=[]
 for rr in hist.sort_values(['date','id']).itertuples():
  if pd.isna(rr.winner) or rr.winner not in (rr.away,rr.home):continue
  f=features(rr.away,rr.home,rr.date)
  if min(f['counts'])<5:continue
  rows.append(dict(id=rr.id,date=rr.date,away=rr.away,home=rr.home,y=int(rr.winner==rr.home),**{k:f[k] for k in ['A','B','C','F']}))
 b=pd.DataFrame(rows); dates=sorted(b.date.unique()); cutoff=pd.Timestamp(dates[int(len(dates)*.7)]); train=b[b.date<cutoff].copy(); test=b[b.date>=cutoff].copy(); model=make_pipeline(StandardScaler(),LogisticRegression(C=0.25,max_iter=1000)); model.fit(train.F.tolist(),train.y);test['D']=model.predict_proba(test.F.tolist())[:,1]
 def metrics(df,col):
  y=df.y.to_numpy(); p=np.clip(df[col].to_numpy(),1e-8,1-1e-8);return dict(n=len(y),hit=int(((p>=.5)==y).sum()),accuracy=float(((p>=.5)==y).mean()),brier=float(np.mean((p-y)**2)),loss=float(-np.mean(y*np.log(p)+(1-y)*np.log(1-p))))
 scores={k:metrics(test,k) for k in 'ABCD'}; test.drop(columns='F').to_csv(R/'backtest_holdout.csv',index=False); # frozen train fit, no tuning on holdout
 # player conditional model: historical rates, recency-weighted minutes; no lineup verification.
 def player_features(past):
  allr=past[past.situation=='all']; n=allr.gameId.nunique();
  if n<5:return None
  recent=allr.sort_values(['date','gameId']).tail(5).gameId; out={}; lam=shots=0
  for situ,label in [('5on5','ev'),('5on4','pp')]:
   z=past[past.situation==situ]; sec=z.icetime.sum(); histmin=sec/n/60; rmin=z[z.gameId.isin(recent)].icetime.sum()/len(recent)/60; pred=.5*histmin+.5*rmin; xrate=z.I_F_xGoals.sum()*3600/sec if sec else 0; srate=z.I_F_shotsOnGoal.sum()*3600/sec if sec else 0; lam+=xrate*pred/60;shots+=srate*pred/60;out.update({label+'rate':xrate,label+'hist':histmin,label+'proj':pred,label+'shotsrate':srate})
  return dict(**out,n=n,goal=float(-math.expm1(-lam)),xg=lam,shots=shots,over25=float(poisson.sf(2,shots)))
 today=pd.Timestamp(sched['date']); slate=[]; players=[]
 for game in sched['games']:
  if game['started']:continue
  f=features(game['away'],game['home'],today,game['goalies']); pred=float(model.predict_proba([f['F']])[0,1]);slate.append(dict(**game,**{k:f[k] for k in ['A','B','C','am','hm','xam','xhm','scenario','counts']},D=pred,goalieDetails=f['goalies']))
  for tm in [game['away'],game['home']]:
   past=s[(s.date<today)&(s.playerTeam==tm)];
   for (pid,name),z in past.groupby(['playerId','name']):
    # candidate only if played at least one of team's last two games, and last recorded team matches.
    last2=by[tm][by[tm].date<today].tail(2).gameId
    if not z.gameId.isin(last2).any():continue
    last=a[a.playerId==pid].sort_values('date').iloc[-1]
    if last.playerTeam!=tm:continue
    pf=player_features(z)
    if pf:players.append(dict(name=name,team=tm,**pf))
 players.sort(key=lambda r:r['goal'],reverse=True)
 # player holdout conditional on actual participation, rates only prior dates. evaluate 5v5+5v4 observed events.
 pr=[]
 for (pid,tm),z in s.groupby(['playerId','playerTeam']):
  z=z.sort_values('date');
  for day, cur in z[z.date>=cutoff].groupby('date'):
   pf=player_features(z[z.date<day]);
   if not pf:continue
   cur=cur[cur.situation.isin(['5on5','5on4'])];pr.append(dict(goal=int(cur.I_F_goals.sum()>0),p=pf['goal'],shots=float(cur.I_F_shotsOnGoal.sum()),pred=pf['shots']))
 ppd=pd.DataFrame(pr); player_metrics=dict(n=len(ppd),goal_brier=float(((ppd.goal-ppd.p)**2).mean()),shot_mae=float(abs(ppd.shots-ppd.pred).mean()))
 agg=t[t.situation=='all'].set_index('team').xGoalsFor; recon=team.groupby('playerTeam').xf.sum(); dif=(agg-recon).abs(); data=dict(slate=slate,players=players,scores=scores,player_metrics=player_metrics,train=len(train),test=len(test),cutoff=str(cutoff.date()),last=str(team.date.max().date()),games=int(team.gameId.nunique()),unknown=int(hist.winner.isna().sum()),warmup=int(hist.winner.notna().sum()-len(b)),xgMaxDiff=float(dif.max()),stamp=sched['asof'],schedule=sched,modelCoefficients=model.named_steps['logisticregression'].coef_[0].tolist(),modelIntercept=float(model.named_steps['logisticregression'].intercept_[0]),archived=audit[audit.model.notna()].groupby('model').agg(n=('hit','count'),accuracy=('hit','mean'),brier=('brier','mean'),loss=('log_loss','mean')).reset_index().to_dict('records'))
 (R/'dashboard_data.json').write_text(json.dumps(data,allow_nan=False)); pd.DataFrame([{k:v for k,v in j.items() if k not in ['goalies','goalieDetails','counts']}|{'date':sched['date'],'asof':sched['asof'],'status':'prospective_unlocked_snapshot'} for j in slate]).to_csv(R/'forecasts.csv',index=False);pd.DataFrame(players).to_csv(R/'player_board.csv',index=False); (R/'dashboard.html').write_text((R/'template.html').read_text().replace('__DATA__',json.dumps(data,allow_nan=False).replace('</','<\\/'))); print(json.dumps({k:data[k] for k in ['scores','player_metrics','train','test','cutoff','unknown','warmup','xgMaxDiff']},indent=2)); print([(r['away'],r['home'],*[round(r[k],4) for k in 'ABCD'],r['scenario']) for r in slate]);print(players[:5])
if __name__=='__main__':main()
