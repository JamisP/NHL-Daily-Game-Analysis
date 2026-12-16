"""Grade plan_log.csv (only the latest plan for each date counts) against official results. Usage: grade_plan.py <official_results_csv>
Writes plan_graded.csv (plan_log.csv itself is never edited). Moneyline: winner incl. OT/SO.
Puck line: final margin; a shootout game counts as a one-goal game (SO winner +1)."""
import sys, os, pandas as pd, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); f=os.path.join(HERE,'plan_log.csv')
if not os.path.exists(f): sys.exit('no plan log')
L=pd.read_csv(f,dtype={'game_id':str}); L=L[L.created_utc==L.groupby('date_et').created_utc.transform('max')]  # latest plan per date supersedes earlier ones
off=pd.read_csv(sys.argv[1],dtype={'game_id':str}).set_index('game_id')
dec=lambda am: 1+am/100 if am>0 else 1+100/abs(am)
res=[];prof=[]
for _,r in L.iterrows():
    if r.game_id not in off.index: res.append('pending'); prof.append(np.nan); continue
    o=off.loc[r.game_id]; home=r.team==o.home; m=(o.home_score-o.away_score)*(1 if home else -1)
    if r.market=='Moneyline': win=m>0
    else: win=m+float(r.line)>0
    res.append('win' if win else 'loss'); prof.append(round(r.stake*(dec(r.american)-1),2) if win else -r.stake)
L['result']=res; L['profit']=prof; L.to_csv(os.path.join(HERE,'plan_graded.csv'),index=False)
g=L[L.result!='pending']; print(len(g),'graded; staked',g.stake.sum(),'profit',g.profit.sum())
