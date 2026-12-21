#!/bin/bash
# Rebuild the dashboard page for a date. Usage:
#   bash dash_refresh.sh <date> <odds_stamp|none> <v8.8 forecast csv> <slate json> <official csv> <v8.9 forecast csv> "<extra warning 1>" ["<extra warning 2>"]
# Then publish /home/user/nhl_dash/index_beta.html as the artifact's index.html (Beta layout).
# index.html stays the old-layout working copy that refresh_slate.py and the add_*.py scripts edit; never feed them the Beta page.
# Keeps copies in dashboard_v8_8/NHL_Game_Intelligence_v8_8.html and NHL_Game_Intelligence_Beta.html.
set -e
D=/mnt/project-files/dashboard_v8_8; H=/home/user/nhl_dash/index.html
DATE=$1; ODDS=$2; F8=$3; SL=$4; OFF=$5; F9=$6; shift 6
cp $H /tmp/index_pre_$(date -u +%m%d%H%M).html
cd /tmp
python3 -I $D/refresh_slate.py $H $DATE $ODDS $F8 $SL $OFF | tail -1
python3 -I - "$H" "$@" <<'EOF'
import json,sys
H=sys.argv[1];s=open(H).read();i=s.index('const d=')+8;d,e=json.JSONDecoder().raw_decode(s[i:])
d['warnings']+= [w for w in sys.argv[2:] if w]
s=s[:i]+json.dumps(d,separators=(',',':')).replace('</','<\\/')+s[i+e:];open(H,'w').write(s)
EOF
python3 -I $D/embed_betplan.py $H $DATE $F9 | tail -1
python3 -I $D/add_records.py $H | tail -3
python3 -I $D/add_betplan.py $H | tail -1
python3 -I $D/add_cleanup.py $H | grep -v already || true
python3 -I -c "
import re;s=open('$H').read()
for k,m in enumerate(re.findall(r'<script[^>]*>(.*?)</script>',s,re.S)): open(f'/tmp/chk{k}.js','w').write(m)"
for f in /tmp/chk[0-9].js; do node --check $f || { echo "JS CHECK FAILED $f"; exit 1; }; done
cp $H $D/NHL_Game_Intelligence_v8_8.html
# Beta layout (Today, game verdicts, How the model works): same data blocks, re-arranged page
HB=${H%.html}_beta.html
python3 -I $D/apply_nhl_beta.py $H $HB | tail -1
python3 -I -c "
import re;s=open('$HB').read()
for k,m in enumerate(re.findall(r'<script[^>]*>(.*?)</script>',s,re.S)): open(f'/tmp/chkb{k}.js','w').write(m)"
for f in /tmp/chkb[0-9].js; do node --check $f || { echo "BETA JS CHECK FAILED $f"; exit 1; }; done
cp $HB $D/NHL_Game_Intelligence_Beta.html; echo "dashboard ready: publish $HB as index.html"
