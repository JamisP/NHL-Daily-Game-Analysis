import json,glob,math,sys,numpy as np,pandas as pd
from scipy.stats import skellam
R=json.load(open('/mnt/project-files/models/v8_9/model_f89_registry.json'))
D='/tmp/dl/'
st=json.load(open(D+'standings.json'))['standings']
S={t['teamAbbrev']['default']:t for t in st}
TEAMS=list(S)
cols=['team','season','gameId','home_or_away','gameDate','situation','xGoalsFor','xGoalsAgainst','goalsFor','goalsAgainst']
mp=pd.read_csv(D+'all_teams.csv',usecols=cols); mp=mp[mp.season==2026]
F={}
gl=pd.read_csv(D+'goalies26.csv'); gl=gl[gl.situation=='all']
for t in TEAMS:
    a=mp[(mp.team==t)&(mp.situation=='all')].sort_values('gameDate'); n=len(a)
    f5=mp[(mp.team==t)&(mp.situation=='5on5')].sort_values('gameDate')
    pp=mp[(mp.team==t)&(mp.situation=='5on4')]; pk=mp[(mp.team==t)&(mp.situation=='4on5')]
    f={}
    f['xgd_pg']=(a.xGoalsFor.sum()-a.xGoalsAgainst.sum())/n
    f['gd_pg']=(a.goalsFor.sum()-a.goalsAgainst.sum())/n
    f['xg5_share']=f5.xGoalsFor.sum()/(f5.xGoalsFor.sum()+f5.xGoalsAgainst.sum())
    l5=f5.tail(5); f['xg5_share_l5']=l5.xGoalsFor.sum()/(l5.xGoalsFor.sum()+l5.xGoalsAgainst.sum())
    f['special_teams_net']=pp.xGoalsFor.sum()/n-pk.xGoalsAgainst.sum()/n
    g=gl[gl.team==t].copy(); g['g60']=(g.xGoals-g.goals)/(g.icetime/60+600)*60
    f['starter']=g.sort_values('icetime').name.iloc[-1]; f['starter_gsax60']=float(g.sort_values('icetime').g60.iloc[-1])
    f['goalie_mix_gsax60']=float((g.g60*g.icetime).sum()/g.icetime.sum())
    s=S[t]; gp=s['gamesPlayed']
    f['gf_s']=(s['goalFor']+15)/(gp+5); f['ga_s']=(s['goalAgainst']+15)/(gp+5)  # A: prior 3, k=5
    f['n']=n; F[t]=f
GOALIE=sys.argv[1] if len(sys.argv)>1 else 'mix'
def gkey(t): return F[t]['starter_gsax60'] if GOALIE=='starter' else F[t]['goalie_mix_gsax60']
mu=np.array(R['mean']);sc=np.array(R['scale']);co=np.array(R['coef'])
def z(h,a,b2b=0.0):
    fh,fa=F[h],F[a]
    am=(fa['gf_s']+fh['ga_s'])/2; hm=(fh['gf_s']+fa['ga_s'])/2
    A=float(skellam.sf(0,hm,am)+.5*skellam.pmf(0,hm,am))
    x=np.array([fh['xgd_pg']-fa['xgd_pg'],fh['gd_pg']-fa['gd_pg'],fh['xg5_share']-fa['xg5_share'],fh['xg5_share_l5']-fa['xg5_share_l5'],b2b,
       fh['special_teams_net']-fa['special_teams_net'],gkey(h)-gkey(a),math.log(A/(1-A))])
    return float(((x-mu)/sc)@co+R['intercept'])
K=float(sys.argv[3]) if len(sys.argv)>3 else 1.0
N=len(TEAMS); idx={t:i for i,t in enumerate(TEAMS)}
Z=np.zeros((N,N))
for h in TEAMS:
    for a in TEAMS:
        if h!=a: Z[idx[h],idx[a]]=z(h,a)
hfa=Z[~np.eye(N,dtype=bool)].mean(); Z=np.where(np.eye(N,dtype=bool),0,hfa+K*(Z-hfa)); print("hfa",hfa)
# neutral strength: average logit vs field, home and away averaged
neutral={t:np.mean([(Z[idx[t],j]-Z[j,idx[t]])/2 for j in range(N) if j!=idx[t]]) for t in TEAMS}
# remaining schedule
games={}
for f in glob.glob(D+'sched_*.json'):
    for g in json.load(open(f))['games']:
        if g['gameType']==2 and g['gameState'] in('FUT','PRE'): games[g['id']]=(g['homeTeam']['abbrev'],g['awayTeam']['abbrev'])
rem=np.array([(idx[h],idx[a]) for h,a in games.values()])
pts0=np.array([S[t]['points'] for t in TEAMS],float); w0=np.array([S[t]['regulationWins'] if 'regulationWins' in S[t] else S[t]['wins'] for t in TEAMS],float)
conf=np.array([S[t]['conferenceAbbrev'] for t in TEAMS]); div=np.array([S[t]['divisionAbbrev'] for t in TEAMS])
rng=np.random.default_rng(7); NS=int(sys.argv[2]) if len(sys.argv)>2 else 20000; SD=0.15
cup=np.zeros(N); final=np.zeros(N); po=np.zeros(N); cf=np.zeros(N); r2=np.zeros(N); ptsum=np.zeros(N)
def series(h,a,off,zz):
    # h has home ice; 2-2-1-1-1
    wh=0;wa=0
    for k,home in enumerate([1,1,0,0,1,0,1]):
        lg=(zz[h,a] if home else -zz[a,h])+off[h]-off[a]
        if rng.random()<1/(1+math.exp(-lg)): wh+=1
        else: wa+=1
        if wh==4: return h
        if wa==4: return a
for s in range(NS):
    off=rng.normal(0,SD,N)
    lg=Z[rem[:,0],rem[:,1]]+off[rem[:,0]]-off[rem[:,1]]
    hw=rng.random(len(rem))<1/(1+np.exp(-lg)); ot=rng.random(len(rem))<0.23
    pts=pts0.copy(); rw=w0.copy()
    np.add.at(pts,np.where(hw,rem[:,0],rem[:,1]),2); np.add.at(pts,np.where(hw,rem[:,1],rem[:,0])[ot],1)
    np.add.at(rw,np.where(hw,rem[:,0],rem[:,1])[~ot],1)
    key=pts+rw/1000+rng.random(N)/1e6; ptsum+=pts
    bracket={}
    for c in ['E','W']:
        ds=sorted(set(div[conf==c])); tops={};rest=[]
        for d in ds:
            m=[i for i in range(N) if div[i]==d]; m.sort(key=lambda i:-key[i]); tops[d]=m[:3]; rest+=m[3:]
        rest.sort(key=lambda i:-key[i]); wc=rest[:2]
        d1,d2=sorted(ds,key=lambda d:-key[tops[d][0]])
        for i in tops[d1]+tops[d2]+wc: po[i]+=1
        bracket[c]=[(tops[d1][0],wc[1]),(tops[d1][1],tops[d1][2]),(tops[d2][0],wc[0]),(tops[d2][1],tops[d2][2])]
    champs={}
    for c,b in bracket.items():
        rd=[]
        for x,y in b:
            h,a=(x,y) if key[x]>key[y] else (y,x); rd.append(series(h,a,off,Z))
        for i in rd: r2[i]+=1
        rd2=[]
        for x,y in [(rd[0],rd[1]),(rd[2],rd[3])]:
            h,a=(x,y) if key[x]>key[y] else (y,x); rd2.append(series(h,a,off,Z))
        x,y=rd2; h,a=(x,y) if key[x]>key[y] else (y,x); w=series(h,a,off,Z); cf[x]+=1;cf[y]+=1; champs[c]=w; final[w]+=1
    x,y=champs['E'],champs['W']; h,a=(x,y) if key[x]>key[y] else (y,x); cup[series(h,a,off,Z)]+=1
out=pd.DataFrame({'team':TEAMS,'pts_now':pts0,'gp':[S[t]['gamesPlayed'] for t in TEAMS],'proj_pts':ptsum/NS,'playoff':po/NS,'final':final/NS,'cup':cup/NS,
  'neutral_logit':[neutral[t] for t in TEAMS],'xgd_pg':[F[t]['xgd_pg'] for t in TEAMS],'gd_pg':[F[t]['gd_pg'] for t in TEAMS],'xg5':[F[t]['xg5_share'] for t in TEAMS],
  'xg5_l5':[F[t]['xg5_share_l5'] for t in TEAMS],'st_net':[F[t]['special_teams_net'] for t in TEAMS],'g60':[gkey(t) for t in TEAMS],'starter':[F[t]['starter'] for t in TEAMS]}).sort_values('cup',ascending=False)
out['neutral_wp']=1/(1+np.exp(-out.neutral_logit))
pd.set_option('display.width',250); print(out.round(3).to_string(index=False)); out.to_csv(f'/tmp/cup/out_{GOALIE}_{K}.csv',index=False)
print('remaining games',len(rem))
