import urllib.request as U,json,time,re
g=lambda u: json.loads(U.urlopen(U.Request(u,headers={'User-Agent':'tennis-hub/1.0 (https://github.com/pzacsweeps/tennis-hub)'}),timeout=40).read())
for t in ('atp','wta'):
  for d in ('20261230','20261231','20270101','20270102','20270103'):
    try: x=g(f'https://site.api.espn.com/apis/site/v2/sports/tennis/{t}/scoreboard?dates={d}')
    except Exception as e: print('QQ',t,d,e); continue
    for e in x.get('events',[]):
        for gr in e.get('groupings',[]):
            C=gr['competitions']; R={}
            for c in C: k=(c['date'][:10],c.get('round',{}).get('displayName'),c['status']['type']['state']); R[k]=R.get(k,0)+1
            print('QQ',t,d,e['name'],e['date'][:10],gr['grouping']['displayName'],len(C),R)
l=g('https://pzacsweeps.github.io/tennis-hub/data/live.json?z=%d'%time.time()); print('QQ live',l['at'],len(l['matches']),sorted({(m['day'],m['evn'],m['r']) for m in l['matches']},key=str))
for p in ("2027 Brisbane International – Women's singles qualifying","2027 Brisbane International – Women's singles","2027 Brisbane International","2027 Brisbane International – Men's singles"):
    try: w=g('https://en.wikipedia.org/w/api.php?action=parse&prop=wikitext&format=json&formatversion=2&redirects=1&page='+U.quote(p))['parse']['wikitext']; print('QQ wiki',p,len(w),re.findall(r'^=+.*?=+\s*$',w,re.M)[:20])
    except Exception as e: print('QQ wiki',p,'none')
    time.sleep(1)
