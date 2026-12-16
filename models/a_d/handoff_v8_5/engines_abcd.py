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
def fit_engines():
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
 scores={k:metrics(test,k) for k in 'ABCD'}; # no file writes in reusable API

 return features,model,scores,train,test,cutoff

FEATURE_ORDER = ["logit_A", "logit_B", "home_minus_away_team_GSAx60", "away_minus_home_back_to_back", "home_minus_away_special_teams_xG"]

def predict(features,model,away,home,day,starters=None):
    """Home win probabilities; day is YYYY-MM-DD, starters are away/home triples."""
    f=features(away,home,pd.Timestamp(day),starters)
    f['D']=float(model.predict_proba([f['F']])[0,1])
    return f

def main():
    features,model,scores,train,test,cutoff=fit_engines()
    sc=model.named_steps['standardscaler']; lr=model.named_steps['logisticregression']
    params=dict(feature_order=FEATURE_ORDER,mean=sc.mean_.tolist(),scale=sc.scale_.tolist(),variance=sc.var_.tolist(),coefficients=lr.coef_[0].tolist(),intercept=float(lr.intercept_[0]),classes=lr.classes_.tolist(),train_count=len(train),test_count=len(test),cutoff=str(cutoff.date()),C=lr.C,solver=lr.solver,max_iter=lr.max_iter)
    (R/'model_D_weights.json').write_text(json.dumps(params,indent=2))
    print(json.dumps(scores,indent=2))
    ref=pd.read_csv(R/'reference_dec8'/'forecasts.csv'); errors={k:[] for k in 'ABCD'}
    for row in ref.itertuples():
        f=predict(features,model,row.away,row.home,row.date)
        for k in 'ABCD':errors[k].append(abs(f[k]-getattr(row,k)))
    verification=dict(holdout_metrics=scores,reference_date='2026-12-08',reference_games=len(ref),max_absolute_probability_error={k:max(v) for k,v in errors.items()},training_count=len(train),holdout_count=len(test),cutoff=str(cutoff.date()),versions=dict(pandas=pd.__version__,numpy=np.__version__))
    (R/'verification.json').write_text(json.dumps(verification,indent=2))
    print(json.dumps(verification,indent=2))

if __name__=='__main__':main()
