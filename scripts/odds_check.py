import sys,json,os;sys.path.insert(0,'scripts')
import united
from live import get
for y in (2026,2027):
    w=get("https://en.wikipedia.org/w/api.php",action="parse",page=f"{y} United Cup",prop="wikitext",format="json",formatversion=2)["parse"]["wikitext"]
    T=united.ties(w);print('UF',y,len(T),sum(t[5] is not None for t in T))
    for t in T[:70]:
        if y==2026 or t[5] is not None: print('UF',y,t)
    i=w.find('{{United Cup box');print('UF RAW',w[i:i+700].replace('\n','~')) if y==2026 else 0
import json
for n in ('live.json','next.json','meta.json','days.json','events.json'):
    import urllib.request as U
    print('UG',n,U.urlopen(U.Request('https://pzacsweeps.github.io/tennis-hub/data/'+n,headers={'User-Agent':'Mozilla/5.0'})).read().decode())
print('UG wiki',json.dumps(w)); print('UG espn',U.urlopen('https://site.api.espn.com/apis/site/v2/sports/tennis/wta/scoreboard?limit=300&dates=20270101').read().decode().replace('\n',' '))
