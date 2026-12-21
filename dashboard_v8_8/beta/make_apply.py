"""Rebuild dashboard_v8_8/apply_nhl_beta.py after editing beta/app.js or beta/beta.css.

  python3 -I dashboard_v8_8/beta/make_apply.py

apply_nhl_beta.py carries its own copy of the Beta CSS and script so it can run on its own
(the daily refresh fetches it from the dashboard artifact). This swaps in the current files.
"""
import os
D=os.path.dirname(os.path.abspath(__file__)); P=os.path.join(D,'..','apply_nhl_beta.py')
s=open(P,encoding='utf-8').read()
for name,f in (('BETA_CSS','beta.css'),('BETA_JS','app.js')):
    i=s.index('\n'+name+'=')+1; j=s.index('\n',i)
    s=s[:i]+name+'='+repr(open(os.path.join(D,f),encoding='utf-8').read())+s[j:]
open(P,'w',encoding='utf-8').write(s); print('rebuilt apply_nhl_beta.py')
