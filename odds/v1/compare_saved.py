"""Build a model-vs-market file from a saved no-vig CSV (no API call, no credits).
Usage: python compare_saved.py <novig.csv> <forecast_log.csv> [out_dir]"""
import csv, sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from odds_nhl import compare, write_csv

nv_path, fc_path = Path(sys.argv[1]), Path(sys.argv[2])
out = Path(sys.argv[3]) if len(sys.argv) > 3 else nv_path.parent
nv = list(csv.DictReader(nv_path.open(newline='')))
for r in nv:
    r['no_vig_prob'] = float(r['no_vig_prob'])
stamp = nv_path.stem.split('_')[-1]
print(write_csv(out / f'nhl_model_vs_market_{stamp}.csv', compare(nv, fc_path)))
