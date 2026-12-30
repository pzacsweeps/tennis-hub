import json,urllib.request as U
def g(u,h={}):
    try:
        r=U.urlopen(U.Request(u,headers={'User-Agent':'Mozilla/5.0',**h}),timeout=30); b=r.read(); return r.status,b
    except Exception as e: return getattr(e,'code',0),str(e).encode()
B='https://site.api.espn.com/apis/site/v2/sports/'
for p in ['football/nfl','basketball/nba','soccer/eng.1','soccer/esp.1','soccer/ita.1','soccer/ger.1','soccer/fra.1','soccer/all']:
    s,b=g(B+p+'/transactions?limit=100'); print('##',p,s,len(b))
    try:
        d=json.loads(b); print(list(d), d.get('count'),d.get('pageCount'),d.get('season')); 
        for t in d.get('transactions',[])[:4]: print('  ',json.dumps(t)[:420])
    except Exception as e: print(b[:200])
for u in ['https://api-live.euroleague.net/v2/competitions/E/seasons/E2026/clubs/BAR/people','https://api-live.euroleague.net/v2/competitions/E/seasons/E2026/people?limit=3','https://feeds.incrowdsports.com/provider/euroleague-feeds/v2/competitions/E/seasons/E2026/clubs/BAR/people']:
    s,b=g(u); print('##',u,s,len(b),b[:1500])
W='https://en.wikipedia.org/w/api.php?action=query&format=json&list=search&srlimit=12&srsearch='
for q in ['intitle:"EuroLeague" transactions 2026','"2026-27" transactions basketball intitle:transactions','intitle:"football transfers" winter 2026-27','intitle:"transfers" "winter 2026"']:
    s,b=g(W+U.quote(q),{'User-Agent':'pzac-hubs/1.0 (github.com/pzacsweeps)'}); print('##',q,s); 
    try: print([x['title'] for x in json.loads(b)['query']['search']])
    except Exception as e: print(b[:200])
