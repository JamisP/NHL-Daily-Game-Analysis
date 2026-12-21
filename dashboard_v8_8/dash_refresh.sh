#!/bin/bash
# Daily dashboard refresh. Writes the data file only; the page never changes here. Usage:
#   bash dash_refresh.sh <date> <odds_stamp|none> <v8.8 forecast csv> <slate json> <official csv> <v8.9 forecast csv> "<extra warning 1>" ["<extra warning 2>"]
# Then publish /home/user/nhl_dash/data.json as the artifact's data.json (publish_files, patch mode, send only data.json).
# The page (index.html) is static and loads data.json when it opens. It is built from site/beta/ (python3 -I site/beta/build.py)
# and is republished only when the layout changes.
# Keeps a copy in dashboard_v8_8/data.json. The first run starts from that copy, or from the old page with data built in.
set -e
D=/mnt/project-files/dashboard_v8_8; W=/home/user/nhl_dash; J=$W/data.json
DATE=$1; ODDS=$2; F8=$3; SL=$4; OFF=$5; F9=$6; shift 6
mkdir -p $W
if [ ! -f $J ]; then
  if [ -f $D/data.json ]; then cp $D/data.json $J
  elif [ -f $W/index.html ]; then python3 -I $D/export_data.py $W/index.html $J
  else echo "No data.json in $W or $D, and no old page to export it from"; exit 1; fi
fi
cp $J /tmp/data_pre_$(date -u +%m%d%H%M).json
cd /tmp
python3 -I $D/refresh_slate.py $J $DATE $ODDS $F8 $SL $OFF | tail -1
python3 -I - "$J" "$@" <<'EOF'
import json,os,sys
J=sys.argv[1];d=json.load(open(J))
d['warnings']+= [w for w in sys.argv[2:] if w]
json.dump(d,open(J+'.tmp','w'),separators=(',',':'),allow_nan=False);os.replace(J+'.tmp',J)
EOF
python3 -I $D/embed_betplan.py $J $DATE $F9 | tail -1
python3 -I $D/add_market_track.py $J | tail -2
python3 -I $D/check_data.py $J
cp $J $D/data.json; echo "data ready: publish $J as data.json (send only data.json)"
