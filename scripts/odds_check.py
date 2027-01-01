import urllib.request as U,json,re,html
def q(u,j=0):
    try:
        r=U.urlopen(U.Request(u,headers={'User-Agent':'tennis-hub (github.com/pzacsweeps/tennis-hub)'}),timeout=30);d=r.read().decode('utf8','replace');print('UE',r.status,len(d),u[:140]);return json.loads(d) if j else d
    except Exception as e: print('UE',u[:140],type(e).__name__,str(e)[:80])
w=q('https://en.wikipedia.org/w/api.php?format=json&formatversion=2&action=parse&prop=wikitext&page=2027%20United%20Cup',1)['parse']['wikitext'];print('UE RAW',w[w.find('{{United Cup box')-700:].replace('\n','~')[:7000])
r=q('https://en.wikipedia.org/w/api.php?format=json&action=query&prop=revisions&rvlimit=12&rvprop=timestamp|comment&titles=2027%20United%20Cup',1);print('UE REV',[(x['timestamp'],x['comment'][:50]) for p in r['query']['pages'].values() for x in p['revisions']])
d=q('https://www.unitedcup.com/en/scores');b=re.sub(r'(?s)<(script|style).*?</\1>',' ',d);print('UE TXT',re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',b)))[:2500])
print('UE LNK',sorted(set(re.findall(r'(?:href|data-[a-z-]*url|src)="([^"]*(?:score|api|result)[^"]*)"',d)))[:40])
