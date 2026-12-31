import urllib.request as U,json,urllib.parse as P,time
def q(u,b=0):
    try:
        r=U.urlopen(U.Request(u,headers={'User-Agent':'tennis-hub (github.com/pzacsweeps/tennis-hub)'}),timeout=25);d=r.read();print('PB',r.status,u[:150],len(d),r.headers.get('content-type'),r.headers.get('last-modified'));return d
    except Exception as e: print('PB',u[:150],type(e).__name__,str(e)[:80])
for u in ['https://www.protennislive.com/robots.txt','https://wtafiles.wtatennis.com/robots.txt']:
    d=q(u); print('PB   ',(d or b'')[:300])
for u in ['https://www.protennislive.com/posting/2026/339/mds.pdf','https://www.protennislive.com/posting/2026/339/qs.pdf','https://www.protennislive.com/posting/2027/339/qs.pdf','https://wtafiles.wtatennis.com/pdf/draws/2027/800/QS.pdf','https://wtafiles.wtatennis.com/pdf/draws/2026/800/MDS.pdf','https://wtafiles.wtatennis.com/pdf/draws/2027/800/MDS.pdf']: q(u);time.sleep(1)
W='https://en.wikipedia.org/w/api.php?format=json&action=query&list=search&srlimit=50&srsort=last_edit_desc&srprop=timestamp&srsearch='
for s in ['intitle:"2027" intitle:singles insource:"TennisInfobox"','intitle:"2027" hastemplate:"Infobox tennis tournament edition"','intitle:"2027" hastemplate:"Infobox tennis tournament event"','intitle:"2027" hastemplate:"TennisEventInfo"','intitle:"2027" hastemplate:"Infobox tennis event"','intitle:"2027" tennis singles seeds qualifiers draw']:
    d=q(W+P.quote(s)); 
    if d:
        j=json.loads(d);print('PB  ',s,j['query'].get('searchinfo'),[(x['title'],x['timestamp']) for x in j['query']['search']][:40])
    time.sleep(1)
for t in ['2027 Brisbane International','2027 Brisbane International – Women\'s singles']:
    d=q('https://en.wikipedia.org/w/api.php?format=json&formatversion=2&action=parse&prop=templates|categories|wikitext&page='+P.quote(t));j=json.loads(d)['parse'];print('PB  ',t,[x['title'] for x in j['templates']][:30],[c['category'] for c in j['categories']]);w=j['wikitext'];print('PB RAW',(w if 'singles' not in t else w[:900]).replace('\n','~')[:9000])
