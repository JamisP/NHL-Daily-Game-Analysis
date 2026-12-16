"""Fast walk-forward re-implementation of the v8.5 Models A-C feature engine (handoff engines_abcd.py).
Same formulas; per-team cumulative arrays instead of re-filtering frames. All probabilities = HOME win.
Strictly pregame: a game on day d only sees team games with date < d (same-day games excluded)."""
import numpy as np, pandas as pd, math
from scipy.stats import skellam

def pwin(a,h): return float(skellam.sf(0,h,a)+.5*skellam.pmf(0,h,a))
def logit(p): p=min(max(p,1e-6),1-1e-6); return math.log(p/(1-p))

def build_team_table(sk, gl):
    """sk: skater rows aggregated by gameId/date/team/opp/home_or_away/situation (all, 5on4) with I_F_xGoals, I_F_goals.
       gl: goalie rows, situation all: gameId, playerTeam, icetime, xGoals, goals."""
    a=sk[sk.situation=='all'].rename(columns={'I_F_xGoals':'xf','I_F_goals':'gf'})[['gameId','date','playerTeam','opposingTeam','home_or_away','xf','gf']]
    pp=sk[sk.situation=='5on4'].set_index(['gameId','playerTeam']).I_F_xGoals
    a=a.merge(pp.rename('pp').reset_index(),on=['gameId','playerTeam'],how='left'); a['pp']=a.pp.fillna(0)
    o=a[['gameId','playerTeam','xf','gf','pp']].rename(columns={'playerTeam':'opposingTeam','xf':'xa','gf':'ga','pp':'pk'})
    t=a.merge(o,on=['gameId','opposingTeam'],validate='one_to_one')
    g=gl.copy(); g['gsax']=g.xGoals-g.goals
    tg=g.groupby(['gameId','playerTeam'],as_index=False)[['gsax','icetime']].sum()
    t=t.merge(tg,on=['gameId','playerTeam'],validate='one_to_one')   # inner, as in the original
    return t.sort_values(['date','gameId']).reset_index(drop=True)

class Team:
    def __init__(s, df, cols):
        s.d=df.date.values.astype('datetime64[D]'); s.c={k:np.concatenate([[0.],np.cumsum(df[k].values.astype(float))]) for k in cols}
    def idx(s, day): return int(np.searchsorted(s.d, np.datetime64(day,'D'), 'left'))
    def sm(s,k,i,lo=0,prior=3,kk=5): return (s.c[k][i]-s.c[k][lo]+kk*prior)/(i-lo+kk)

def make_feature_fn(team, hx):
    """team: team table (one season). hx: per-team goal history (date, team, gf, ga) for Model A."""
    T={k:Team(v,['xf','xa','gf','ga','pp','pk','gsax','icetime']) for k,v in team.groupby('playerTeam')}
    H={k:Team(v.sort_values('date'),['gf','ga']) for k,v in hx.groupby('team')}
    def grate(t,i):
        if i==0: return 0.
        j=max(0,i-5)
        return .7*(t.c['gsax'][i])/(t.c['icetime'][i]/3600+8)+.3*(t.c['gsax'][i]-t.c['gsax'][j])/((t.c['icetime'][i]-t.c['icetime'][j])/3600+5)
    def feat(away,home,day):
        if away not in T or home not in T or away not in H or home not in H: return None
        ta,th=T[away],T[home]; ia,ih=ta.idx(day),th.idx(day)
        ha,hh=H[away],H[home]; ja,jh=ha.idx(day),hh.idx(day)
        af,aa=ha.sm('gf',ja),ha.sm('ga',ja); hf,haa=hh.sm('gf',jh),hh.sm('ga',jh)
        am,hm=(af+haa)/2,(hf+aa)/2; A=pwin(am,hm)
        xr=lambda t,i,k:.7*t.sm(k,i)+.3*t.sm(k,i,max(0,i-10))
        xam=(xr(ta,ia,'xf')+xr(th,ih,'xa'))/2; xhm=(xr(th,ih,'xf')+xr(ta,ia,'xa'))/2; B=pwin(xam,xhm)
        ga_,gh_=grate(ta,ia),grate(th,ih); C=pwin(max(.25,xam-gh_),max(.25,xhm-ga_))
        d=np.datetime64(day,'D')
        r=[int(i>0 and (d-t.d[i-1]).astype(int)==1) for t,i in [(ta,ia),(th,ih)]]
        sp=(th.sm('pp',ih,prior=.5)-th.sm('pk',ih,prior=.5))-(ta.sm('pp',ia,prior=.5)-ta.sm('pk',ia,prior=.5))
        return dict(A=A,B=B,C=C,x1=logit(A),x2=logit(B),x3=gh_-ga_,x4=r[0]-r[1],x5=sp,n_away=ia,n_home=ih)
    return feat
XCOLS=['x1','x2','x3','x4','x5']
