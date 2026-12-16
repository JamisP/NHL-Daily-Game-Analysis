import sys, ast, re, math
import pandas as pd, numpy as np
from sklearn.linear_model import LogisticRegression
src=open(sys.argv[1]).read(); CITIES=ast.literal_eval(re.search(r"CITIES=(\{.*?\})\n",src).group(1))
rec=pd.read_csv(sys.argv[2])
sk=pd.read_csv('/tmp/nhl_raw/sk/2026.csv',usecols=['gameId','gameDate','playerTeam','opposingTeam','home_or_away','situation','I_F_xGoals','I_F_goals','I_F_faceOffsWon','icetime'],low_memory=False)
go=pd.read_csv('/tmp/nhl_raw/go/2026.csv',usecols=['playerId','name','gameId','playerTeam','situation','icetime','xGoals','goals'])
tg=sk.groupby(['gameId','gameDate','playerTeam','opposingTeam','home_or_away','situation'])[['I_F_xGoals','I_F_goals','I_F_faceOffsWon']].sum().reset_index()
p=tg.pivot_table(index=['gameId','gameDate','playerTeam','opposingTeam','home_or_away'],columns='situation',values=['I_F_xGoals','I_F_goals','I_F_faceOffsWon']).reset_index()
p.columns=['_'.join([c for c in col if c]) for col in p.columns]
opp=p[['gameId','playerTeam','I_F_xGoals_5on5','I_F_xGoals_all','I_F_goals_all','I_F_xGoals_4on5','I_F_faceOffsWon_all']].rename(columns={'playerTeam':'opposingTeam','I_F_xGoals_5on5':'xga5','I_F_xGoals_all':'xgaall','I_F_goals_all':'ga','I_F_xGoals_4on5':'shxga','I_F_faceOffsWon_all':'fol'})
t=p.merge(opp,on=['gameId','opposingTeam'])
t['date']=pd.to_datetime(t.gameDate.astype(str))
# goalie: starter = most icetime 'all'; team GSAx all
ga=go[go.situation=='all'].copy(); ga['gsax']=ga.xGoals-ga.goals
st=ga.sort_values('icetime').groupby(['gameId','playerTeam']).tail(1)[['gameId','playerTeam','playerId']]
t=t.merge(st,on=['gameId','playerTeam'])
t=t.merge(ga.groupby(['gameId','playerTeam']).gsax.sum().rename('tgsax').reset_index(),on=['gameId','playerTeam'])
gstats=ga[['gameId','playerId','icetime','gsax']].merge(t[['gameId','date']].drop_duplicates(),on='gameId')
t=t.sort_values('date')
rows=[]
for team,g in t.groupby('playerTeam'):
    g=g.sort_values('date').reset_index(drop=True)
    venue=np.where(g.home_or_away=='HOME',team,g.opposingTeam)
    for i in range(len(g)):
        pr=g.iloc[:i]; r=g.iloc[i]
        d=dict(gameId=r.gameId,team=team,date=r.date,home=r.home_or_away=='HOME',n=i)
        if i>=1:
            d['xg5_share']=pr.I_F_xGoals_5on5.sum()/(pr.I_F_xGoals_5on5.sum()+pr.xga5.sum())
            d['gd_pg']=(pr.I_F_goals_all.sum()-pr.ga.sum())/i
            d['xgd_pg']=(pr.I_F_xGoals_all.sum()-pr.xgaall.sum())/i
            d['pp_xg_pg']=pr.I_F_xGoals_5on4.sum()/i
            d['pk_xga_pg']=pr.shxga.sum()/i
            d['fo_share']=pr.I_F_faceOffsWon_all.sum()/(pr.I_F_faceOffsWon_all.sum()+pr.fol.sum())
            d['team_gsax_pg']=pr.tgsax.sum()/i
            l5=pr.tail(5); d['xg5_share_l5']=l5.I_F_xGoals_5on5.sum()/(l5.I_F_xGoals_5on5.sum()+l5.xga5.sum())
            d['rest']=min((r.date-pr.date.iloc[-1]).days-1,4); d['b2b']=int(d['rest']==0)
            a,b=CITIES.get(venue[i-1]),CITIES.get(venue[i])
            if a and b:
                P,Q=map(math.radians,[a[0],b[0]]);dl=math.radians(b[1]-a[1]);x=math.sin((Q-P)/2)**2+math.cos(P)*math.cos(Q)*math.sin(dl/2)**2
                d['travel_km']=6371*2*math.asin(min(1,math.sqrt(x)));d['tz']=abs(a[2]-b[2])
            d['games_7d']=((pr.date>r.date-pd.Timedelta(days=7))).sum()
        # starter prior GSAx/60, shrunk with 600 min prior
        sp=gstats[(gstats.playerId==r.playerId)&(gstats.date<r.date)]
        mins=sp.icetime.sum()/60; d['starter_gsax60']=sp.gsax.sum()/(mins+600)*60
        rows.append(d)
F=pd.DataFrame(rows)
H=F[F.home].drop(columns='home').set_index('gameId'); A=F[~F.home].drop(columns=['home','date']).set_index('gameId')
G=H.join(A,lsuffix='_h',rsuffix='_a')
# labels: raw goals, overridden by reconciled official
lab=t[t.home_or_away=='HOME'][['gameId','I_F_goals_all','ga']].set_index('gameId')
lab['y']=np.where(lab.I_F_goals_all>lab.ga,1.,np.where(lab.I_F_goals_all<lab.ga,0.,np.nan))
off=rec.set_index('id').home_win; lab.loc[lab.index.isin(off.index),'y']=off
G=G.join(lab.y)
feats={}
for f in ['xg5_share','xg5_share_l5','gd_pg','xgd_pg','pp_xg_pg','pk_xga_pg','fo_share','team_gsax_pg','starter_gsax60','rest','travel_km','tz','games_7d']:
    G[f+'_diff']=G[f+'_h']-G[f+'_a']; feats[f]=f+'_diff'
G['b2b_diff']=G.b2b_h-G.b2b_a; feats['b2b']='b2b_diff'
G['st_diff']=(G.pp_xg_pg_h-G.pk_xga_pg_h)-(G.pp_xg_pg_a-G.pk_xga_pg_a); feats['special_teams_net']='st_diff'
G=G[(G.n_h>=5)&(G.n_a>=5)].sort_values('date').dropna(subset=['y'])
G.to_csv('/tmp/nhl_work/factor_games.csv')
dates=sorted(G.date.unique()); start=pd.Timestamp('2026-10-25')
def wf(cols,C=0.5):
    out=[]
    for d in [x for x in dates if x>=start]:
        tr=G[G.date<d].dropna(subset=cols); te=G[G.date==d].dropna(subset=cols)
        if len(te)==0: continue
        if cols:
            X=tr[cols].values; mu=X.mean(0); sd=X.std(0)+1e-9
            m=LogisticRegression(C=C).fit((X-mu)/sd,tr.y); pr=m.predict_proba((te[cols].values-mu)/sd)[:,1]
        else: pr=np.full(len(te),(tr.y.sum()+1)/(len(tr)+2))
        out+=list(zip(te.index,pr))
    return pd.Series(dict(out))
base=wf([]); y=G.y
def sc(p):
    yy=y.loc[p.index]; pc=p.clip(1e-6,1-1e-6)
    return ((pc-yy)**2).mean(), -(yy*np.log(pc)+(1-yy)*np.log(1-pc)).mean(), ((pc>.5)==yy).mean()
rng=np.random.default_rng(0)
def boot(p,q):
    yy=y.loc[p.index].values;a=(p.values-yy)**2;b=(q.loc[p.index].values-yy)**2;d=b-a
    bs=[d[rng.integers(0,len(d),len(d))].mean() for _ in range(2000)];return d.mean(),np.percentile(bs,2.5),np.percentile(bs,97.5)
print('games evaluated',len(base),'from',start.date(),'home win rate',y.loc[base.index].mean().round(3))
print('coin flip brier .25; base',[round(v,4) for v in sc(base)])
res=[]
for k,c in feats.items():
    p=wf([c]); b,l,a=sc(p); d,lo,hi=boot(p,base.loc[p.index])
    res.append((k,len(p),round(b,4),round(l,4),round(a,3),round(d*1000,2),round(lo*1000,2),round(hi*1000,2)))
allc=list(feats.values())
for name,cols in [('ALL factors',allc),('xG5+goalie+ST+rest',[feats['xg5_share'],feats['starter_gsax60'],feats['special_teams_net'],feats['rest']])]:
    p=wf(cols,C=0.1); b,l,a=sc(p); d,lo,hi=boot(p,base.loc[p.index]); res.append((name,len(p),round(b,4),round(l,4),round(a,3),round(d*1000,2),round(lo*1000,2),round(hi*1000,2)))
R=pd.DataFrame(res,columns=['factor','n','brier','logloss','acc','brier_gain_x1000','ci_lo','ci_hi']).sort_values('brier')
print(R.to_string(index=False)); R.to_csv('/tmp/nhl_work/factor_results.csv',index=False)
print(G[list(feats.values())].corr().round(2).loc[['xg5_share_diff','gd_pg_diff','xgd_pg_diff','team_gsax_pg_diff','starter_gsax60_diff'],['xg5_share_diff','gd_pg_diff','xgd_pg_diff','team_gsax_pg_diff','starter_gsax60_diff']])
