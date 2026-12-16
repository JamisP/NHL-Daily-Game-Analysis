#!/bin/bash
# Morning run (Dec 14 on): stats from moneypuck.com, yesterday's finals + grading, today's slate + locks (v8.8, v8.9, v9.0).
# Usage: bash morning_run.sh <yesterday YYYY-MM-DD> <today YYYY-MM-DD> <previous official csv basename date YYYY-MM-DD>
# Writes new files only (dated results CSV, forecast logs, saved raw pages); appends to results logs. db_write and publish are done separately.
set -u
P=/mnt/project-files; A=$P/analysis_2026-11-30; S=$P/models/v8_9/daily_steps.py; Y=$1; T=$2; PREV=$3
YT=${Y:5:2}${Y:8:2}; TT=${T:5:2}${T:8:2}
ls /tmp/nhl_hist >/dev/null 2>&1 || { echo "NO /tmp/nhl_hist: rebuild needed"; exit 1; }
rm -rf /tmp/mp_dl && mkdir -p /tmp/mp_dl/gl /tmp/nhlapi /tmp/df && cd /tmp/mp_dl
curl -sS --max-time 180 -o all_teams.csv https://moneypuck.com/moneypuck/playerData/careers/gameByGame/all_teams.csv -w "moneypuck teams %{http_code}\n"
curl -sS --max-time 60 -o goalies_szn.csv https://moneypuck.com/moneypuck/playerData/seasonSummary/2026/regular/goalies.csv -w "moneypuck goalies %{http_code}\n"
python3 -I -c "
import pandas as pd;g=pd.read_csv('/tmp/mp_dl/goalies_szn.csv');open('/tmp/mp_dl/gids.txt','w').write('\n'.join(map(str,g.playerId.unique())))
a=pd.read_csv('/tmp/mp_dl/all_teams.csv',usecols=['season','gameDate']);print('moneypuck teams max',a[a.season==2026].gameDate.max())"
for id in $(cat gids.txt); do curl -sS --max-time 30 -o gl/$id.csv https://moneypuck.com/moneypuck/playerData/careers/gameByGame/regular/goalies/$id.csv -w "%{http_code}\n"; done | sort | uniq -c
cd /tmp/nhlapi && curl -sS --max-time 30 -o score_$YT.json https://api-web.nhle.com/v1/score/$Y && curl -sS --max-time 30 -o score_$TT.json https://api-web.nhle.com/v1/score/$T
for t in $(python3 -I -c "
import json
for g in json.load(open('/tmp/nhlapi/score_$YT.json'))['games']: print(g['homeTeam']['abbrev'])"); do curl -sS --max-time 30 -o cs_$t.json https://api-web.nhle.com/v1/club-schedule-season/$t/20262027; done
date -u +%Y-%m-%dT%H:%MZ > ts.txt
cd /tmp/df && curl -sS --max-time 30 -A "Mozilla/5.0" -o df$TT.html https://www.dailyfaceoff.com/starting-goalies/$T -w "dailyfaceoff %{http_code}\n"
RT=$(date -u +%Y-%m-%dT%H:%MZ); cp df$TT.html $P/models/v8_8/dailyfaceoff_${T}_read$(date -u +%H%M)Z.html
cd /tmp
python3 -I $S results $Y $A/nhl_official_results_2026-27_through_$PREV.csv $A/nhl_official_results_2026-27_through_$Y.csv | grep -v "^still pending: 20260200\|^still pending: 20260201\|^still pending: 20260202\|^still pending: 20260203\|^still pending: 20260204"
python3 -I $S grade $Y $A/nhl_official_results_2026-27_through_$Y.csv
if [ -f $P/models/v9_0/forecast_log_v9_0_$Y.csv ]; then python3 -I $P/models/v9_0/grade_v90.py $P/models/v9_0/forecast_log_v9_0_$Y.csv $A/nhl_official_results_2026-27_through_$Y.csv | tail -2; else echo "no v9.0 forecast for $Y"; fi
(cd $P/betting/v2 && python3 -I grade_plan.py $A/nhl_official_results_2026-27_through_$Y.csv)
rm -rf /tmp/nhl_hist_bak && cp -r /tmp/nhl_hist /tmp/nhl_hist_bak
python3 -I $P/models/v8_9/mp_direct.py /tmp/mp_dl/all_teams.csv /tmp/mp_dl/gl | tail -1
D=$P/moneypuck_2026-27/${T}_direct/; mkdir -p $D
python3 -I -c "
import pandas as pd,glob
a=pd.read_csv('/tmp/mp_dl/all_teams.csv');a[a.season==2026].to_csv('$D/all_teams_2026.csv.gz',index=False)
g=pd.concat([pd.read_csv(f) for f in glob.glob('/tmp/mp_dl/gl/*.csv')]);g[g.season==2026].to_csv('$D/goalies_gbg_2026.csv.gz',index=False)"
cp /tmp/mp_dl/goalies_szn.csv $D
python3 -I $P/models/v8_8/factors_hist.py /tmp/nhl_export/04_engine/v0_2/context_features.py $A/nhl_official_results_2026-27_through_$Y.csv >/dev/null 2>&1
python3 -I -c "
import pandas as pd;print('team_table through',pd.read_csv('/tmp/nhl_hist/team_table.csv.gz').date.max())"
python3 -I $S slate $T /tmp/df/df$TT.html $RT $P/models/v8_8/slate_$T.json || exit 1
C=/tmp/nhl_export/04_engine/v0_2/context_features.py; O=$A/nhl_official_results_2026-27_through_$Y.csv
cd $P/models/v8_8 && python3 -I model_f_daily.py $C $O model_f_registry.json slate_$T.json forecast_log_v8_8_$T.csv $T >/dev/null
cd $P/models/v8_9 && python3 -I model_f89_daily.py $C $O model_f89_registry.json ../v8_8/slate_$T.json forecast_log_v8_9_$T.csv $T >/dev/null
cd $P/models/v9_0 && (python3 -I model_f90_daily.py $P/models/v8_9/forecast_log_v8_9_$T.csv $O forecast_log_v9_0_$T.csv >/dev/null 2>&1 && echo "v9.0 locked" || echo "v9.0 FAILED")
python3 -I -c "
import pandas as pd,json
P='$P';o=pd.read_csv(P+'/analysis_2026-11-30/nhl_official_results_2026-27_through_$Y.csv');o=o[o.game_date_et=='$Y']
ops=[dict(op='set',path=f'results/{r.game_id}',data=dict(away=r.away,away_score=int(r.away_score),date=r.game_date_et,home=r.home,home_score=int(r.home_score),id=str(r.game_id),period=r.last_period_type,source=f'api-web.nhle.com score + {r.home} season feed',winner=r.home if r.home_win else r.away)) for r in o.itertuples() if r.verification=='two official sources']
ops+=[dict(op='set',path='schedule/'+g['id'],data=dict(away=g['away'],date='$T',home=g['home'],id=g['id'],source='api-web.nhle.com score $T',start_utc=g['start_utc'])) for g in json.load(open(P+'/models/v8_8/slate_$T.json'))]
json.dump(ops,open('/tmp/db_ops_$T.json','w'))
a=pd.read_csv(P+'/models/v8_8/forecast_log_v8_8_$T.csv');print(a[['away','home','start_utc','F_team_home']].to_string())
print('db ops',len(ops))"
