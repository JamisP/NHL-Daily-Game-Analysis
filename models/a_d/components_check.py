"""Out-of-selection check: key variants scored on 2019-20..2025-26 and 2026-27 only, plus market games."""
import pathlib,pandas as pd,numpy as np
OUT=pathlib.Path(__file__).parent
p=pd.read_csv(OUT/'components_preds.csv.gz'); e=pd.read_csv(OUT/'eval_all_games.csv.gz')[['gameId','MKT','F_locked']]
p=p.merge(e,on='gameId',how='left'); rng=np.random.default_rng(2)
def ci(a,b,m):
    x=(((p[a]-p.y)**2)-((p[b]-p.y)**2))[m].values; bs=[x[rng.integers(0,len(x),len(x))].mean() for _ in range(3000)]
    return f"{x.mean()*1000:+.2f} [{np.percentile(bs,2.5)*1000:+.2f}, {np.percentile(bs,97.5)*1000:+.2f}] n={m.sum()}"
pairs=[('Lean7 + A_goals_logit','F_wf'),('F Lean7','F_wf'),('F + A_goals_logit','F_wf'),('Lean7 + A_goals_logit','F Lean7'),('D + starter_gsax60_d','D_wf'),('D - C_goalie_rate','D_wf'),('solo:A_goals_logit','A'),('solo:B_xg_logit','B'),('Lean7 + A_goals_logit','D_wf')]
for lab,m in [('2019-25',(p.season>=2019)&(p.season<=2025)),('2026-27',p.season==2026)]:
    print('==',lab)
    for a,b in pairs: print(f'{a} minus {b}: {ci(a,b,m)}')
m=p.MKT.notna()
for c in ['Lean7 + A_goals_logit','F Lean7','F_wf','D_wf','F_locked','MKT','A','solo:A_goals_logit']:
    q=p[m]; print(c,'n',len(q),'brier',round(((q[c]-q.y)**2).mean(),4),'W',int(((q[c]>.5)==(q.y==1)).sum()))
