"""Arena locations for travel and time-zone features: team -> (latitude, longitude, UTC offset in standard time).

Reconstructed Dec 2026 for the standalone refresh, because the original v0.2 context_features.py
(which held the same CITIES table) was never committed. Coordinates were solved from the travel_km values
in models/a_d/f_features_2008_2026_dec8.csv.gz (261 team pairs, 2026-27) and match them to within 0.1 km.
ARI/PHX/ATL are arena estimates (no 2026-27 games to check against). Scripts read the CITIES line with a regex,
so keep it on one line. MoneyPuck's older abbreviations (L.A, N.J, S.J, T.B) and past franchises are included.
"""
CITIES={'ANA':(33.797,-117.906,-8),'ARI':(33.532,-112.261,-7),'PHX':(33.532,-112.261,-7),'ATL':(33.757,-84.396,-5),'BOS':(42.356,-71.068,-5),'BUF':(42.886,-78.878,-5),'CAR':(35.776,-78.648,-5),'CBJ':(39.956,-83.008,-5),'CGY':(51.047,-114.075,-7),'CHI':(41.876,-87.637,-6),'COL':(39.737,-104.997,-7),'DAL':(32.776,-96.807,-6),'DET':(42.326,-83.058,-5),'EDM':(53.547,-113.495,-7),'FLA':(26.166,-80.338,-5),'LAK':(34.047,-118.246,-8),'L.A':(34.047,-118.246,-8),'MIN':(44.946,-93.097,-6),'MTL':(45.496,-73.578,-5),'NJD':(40.736,-74.178,-5),'N.J':(40.736,-74.178,-5),'NSH':(36.156,-86.788,-6),'NYI':(40.716,-73.738,-5),'NYR':(40.746,-73.998,-5),'OTT':(45.296,-75.928,-5),'PHI':(39.946,-75.168,-5),'PIT':(40.436,-80.008,-5),'SEA':(47.607,-122.335,-8),'SJS':(37.337,-121.896,-8),'S.J':(37.337,-121.896,-8),'STL':(38.626,-90.207,-6),'TBL':(27.946,-82.468,-5),'T.B':(27.946,-82.468,-5),'TOR':(43.646,-79.388,-5),'UTA':(40.757,-111.896,-7),'VAN':(49.277,-123.125,-8),'VGK':(36.167,-115.146,-8),'WPG':(49.896,-97.147,-6),'WSH':(38.896,-77.048,-5)}
