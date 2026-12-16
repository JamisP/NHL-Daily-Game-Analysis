import sys, zipfile, pandas as pd
src, out = sys.argv[1], sys.argv[2]
SK=['gameId','season','gameDate','playerTeam','opposingTeam','home_or_away','situation','I_F_xGoals','I_F_goals','I_F_faceOffsWon']
GO=['playerId','gameId','playerTeam','situation','icetime','xGoals','goals']
def opener(p):
    if p.endswith('.zip'):
        z=zipfile.ZipFile(p); return z.open(z.infolist()[0])
    return open(p,'rb')
parts=[]
for p in sys.argv[3].split('|'):
    for ch in pd.read_csv(opener(p),usecols=SK,chunksize=2_000_000,low_memory=False):
        ch=ch[ch.situation.isin(['all','5on5','5on4','4on5'])]
        ch=ch[(ch.gameId//10000)%100==2]
        parts.append(ch.groupby(['gameId','season','gameDate','playerTeam','opposingTeam','home_or_away','situation'])[['I_F_xGoals','I_F_goals','I_F_faceOffsWon']].sum())
    print('done',p,flush=True)
sk=pd.concat(parts).groupby(level=list(range(7))).sum().reset_index()
sk.to_csv(out+'_team_sk.csv.gz',index=False)
gp=[]
for p in sys.argv[4].split('|'):
    g=pd.read_csv(opener(p),usecols=GO); g=g[(g.situation=='all')&((g.gameId//10000)%100==2)]; gp.append(g)
pd.concat(gp).to_csv(out+'_goalie.csv.gz',index=False)
print('rows',len(sk))
