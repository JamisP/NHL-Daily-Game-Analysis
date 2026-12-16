import zipfile, pandas as pd
P='/mnt/project-files/'
C=['playerId','gameId','season','playerTeam','opposingTeam','home_or_away','gameDate','position','situation','icetime','gameScore','I_F_xGoals','I_F_points','OnIce_F_xGoals','OnIce_A_xGoals']
fs=[P+'Hockey Data/gameskater2008_to_2024.zip',P+'Hockey Data/gameskater2026.zip',P+'moneypuck_2026-27/2026-12-08/gameSkateDec8.zip']
out=[]
for p in fs:
    z=zipfile.ZipFile(p)
    for ch in pd.read_csv(z.open(z.infolist()[0]),usecols=C,chunksize=2_000_000,low_memory=False):
        ch=ch[(ch.situation=='all')&((ch.gameId//10000)%100==2)].drop(columns='situation')
        out.append(ch)
    print('done',p,flush=True)
d=pd.concat(out).drop_duplicates(['playerId','gameId'])
d.to_parquet('/tmp/ctx/pg.parquet') if False else d.to_csv('/tmp/ctx/pg.csv.gz',index=False)
print(len(d), d.season.value_counts().sort_index().to_dict())
