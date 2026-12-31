import urllib.request as U,json,time,re,urllib.parse
g=lambda u: json.loads(U.urlopen(U.Request(u,headers={'User-Agent':'tennis-hub/1.0 (https://github.com/pzacsweeps/tennis-hub)'}),timeout=40).read())

import sys; sys.path.insert(0,'scripts')
import live
x=g('https://site.api.espn.com/apis/site/v2/sports/tennis/wta/scoreboard?dates=20270101')
for e in x.get('events',[]):
    for gr in e.get('groupings',[]):
        for c in gr['competitions']:
            if 'Qual' in c.get('round',{}).get('displayName','') or c['date']<'2027-01-04' and gr['grouping']['displayName']=="Women's Singles": print('QQ E',c['date'],c.get('timeValid'),c['round']['displayName'],[a.get('athlete',{}).get('displayName') for a in c['competitors']])
w=g('https://en.wikipedia.org/w/api.php?action=parse&prop=wikitext&format=json&formatversion=2&page='+U.quote("2027 Brisbane International – Women's singles"))['parse']['wikitext']
md,qd=live.draws(w)
print('QQ W',{r:sum(1 for m in L if m[0] and m[1]) for r,L in md.items()},{r:[(a and a[0],b and b[0]) for a,b in L] for r,L in qd.items()})
i=w.find('==Qualifying'); print('QQ RAW',w[i:i+2500].replace('\n','~'))
r=g('https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch='+U.quote('intitle:"2027" intitle:singles')+'&srlimit=50&format=json'); print('QQ T',[z['title'] for z in r['query']['search']])
