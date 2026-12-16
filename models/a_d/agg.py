import sys, zipfile, pandas as pd
P='/mnt/project-files/'
SK=['gameId','season','gameDate','playerTeam','opposingTeam','home_or_away','situation','I_F_xGoals','I_F_goals']
GO=['name','gameId','season','gameDate','playerTeam','situation','icetime','xGoals','goals']
def op(p):
    z=zipfile.ZipFile(p); return z.open(z.infolist()[0])
sk=[P+'Hockey Data/gameskater2008_to_2024.zip',P+'Hockey Data/gameskater2026.zip',P+'moneypuck_2026-27/2026-12-08/gameSkateDec8.zip']
go=[P+'Hockey Data/gamegoalie2008_to_2024.zip',P+'Hockey Data/teamgoalie2026.zip',P+'moneypuck_2026-27/2026-12-08/gameGoalieDec8.zip']
parts=[]
for p in sk:
    for ch in pd.read_csv(op(p),usecols=SK,chunksize=2_000_000,low_memory=False):
        ch=ch[ch.situation.isin(['all','5on4'])&((ch.gameId//10000)%100==2)]
        parts.append(ch.groupby(['gameId','season','gameDate','playerTeam','opposingTeam','home_or_away','situation'])[['I_F_xGoals','I_F_goals']].sum())
    print('done',p,flush=True)
s=pd.concat(parts).groupby(level=list(range(7))).sum().reset_index()
s.to_csv('/tmp/agg/team_sk.csv.gz',index=False)
gp=[]
for p in go:
    g=pd.read_csv(op(p),usecols=GO); gp.append(g[(g.situation=='all')&((g.gameId//10000)%100==2)])
pd.concat(gp).to_csv('/tmp/agg/goalie.csv.gz',index=False); print('ok',len(s))
