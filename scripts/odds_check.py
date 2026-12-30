import json,urllib.request as U,re,collections
def g(u,h={}):
    try:
        r=U.urlopen(U.Request(u,headers={'User-Agent':'pzac-hubs/1.0 (github.com/pzacsweeps)',**h}),timeout=60); return r.status,r.read()
    except Exception as e: return getattr(e,'code',0),str(e).encode()
s,b=g('https://api-live.euroleague.net/v2/competitions/E/seasons/E2026/people?limit=2000'); d=json.loads(b); L=d['data']; print('people',d.get('total'),len(L),collections.Counter((x['type'],x['typeName'],x['active']) for x in L))
P=[x for x in L if x['type']=='J']
for x in sorted(P,key=lambda x:x['startDate'],reverse=True)[:25]: print(x['startDate'][:10],x['endDate'][:10],x['active'],x['club']['code'],x['person']['name'],'|',x['lastTeam'])
print('inactive'); 
for x in [x for x in P if not x['active']][:25]: print(x['startDate'][:10],x['endDate'][:10],x['club']['code'],x['person']['name'],x['lastTeam'])
print(collections.Counter(x['endDate'][:10] for x in P).most_common(12))
W='https://en.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&'
T=[]
for n in ['List of English football transfers','List of Spanish football transfers','List of Italian football transfers','List of German football transfers','List of French football transfers']:
    for q in ['winter 2026–27','January 2027','winter 2026-27','summer 2026']: T.append(f'{n} {q}')
T+=['2026–27 EuroLeague transactions','List of 2026–27 EuroLeague season transactions','List of 2026–27 NBA season transactions','2026–27 Premier League']
s,b=g(W+'titles='+U.quote('|'.join(T))+'&prop=info&redirects=1'); print([(p['title'],p.get('missing'),p.get('touched'),p.get('length')) for p in json.loads(b)['query']['pages']])
for q in ['intitle:"football transfers" 2026–27','intitle:"football transfers" "2026–27" winter','EuroLeague transactions 2026–27 intitle:transactions']:
    s,b=g(W+'list=search&srlimit=15&srsearch='+U.quote(q)); print(q,[x['title'] for x in json.loads(b)['query']['search']])
for p in ['eng.1','esp.1']:
  s,b=g(f'https://site.api.espn.com/apis/site/v2/sports/soccer/{p}/news?limit=5'); print(p,s,len(b))
  s,b=g(f'https://site.web.api.espn.com/apis/v2/sports/soccer/transfers?league={p}'); print(p,s,b[:300])
s,b=g('https://www.espn.com/soccer/transfers',{'User-Agent':'Mozilla/5.0'}); print('espn page',s,len(b)); i=b.find(b'transfers"'); print(re.findall(rb'"transfers?":.{0,900}',b)[:2])
s,b=g('https://sports.core.api.espn.com/v2/sports/soccer/leagues/eng.1/transactions?limit=5'); print('core',s,b[:500])
s,b=g('https://sports.core.api.espn.com/v2/sports/soccer/leagues/eng.1/seasons/2026?lang=en'); print('core2',s,re.findall(rb'"([a-z]+)":\{"\$ref',b))
