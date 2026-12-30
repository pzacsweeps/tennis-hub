import json,urllib.request as U,re
def g(u,h={}):
    try:
        r=U.urlopen(U.Request(u,headers={'User-Agent':'pzac-hubs/1.0 (github.com/pzacsweeps)',**h}),timeout=60); return r.status,r.read().decode('utf-8','replace')
    except Exception as e: return getattr(e,'code',0),str(e)
s,b=g('https://www.soccernews.com/robots.txt'); print('robots',s,b[:900])
for u in ['https://www.soccernews.com/soccer-transfers/','https://www.soccernews.com/soccer-transfers/english-premier-league-transfers/','https://www.soccernews.com/soccer-transfers/spanish-la-liga-transfers/']:
    s,b=g(u,{'User-Agent':'Mozilla/5.0'}); print('##',u,s,len(b)); print(sorted(set(re.findall(r'href="([^"]*transfers[^"]*)"',b)))[:30]); i=b.find('<table'); print(i,re.sub(r'\s+',' ',b[i:i+2500]))
W='https://en.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&'
T=[f'List of {n} football transfers winter 2025–26' for n in ('English','Spanish','Italian','German','French')]+['2026–27 Arsenal F.C. season','2026–27 FC Barcelona season','2026–27 Inter Milan season','2026–27 FC Bayern Munich season','2026–27 Paris Saint-Germain FC season']
s,b=g(W+'titles='+U.quote('|'.join(T))+'&prop=revisions&rvprop=content&rvslots=main&redirects=1')
for p in json.loads(b)['query']['pages']:
    t=p.get('revisions',[{}])[0].get('slots',{}).get('main',{}).get('content','') if 'missing' not in p else ''
    print('@@',p['title'],len(t))
    i=t.find('==Transfers') if 'List' not in p['title'] else t.find('==')
    m=re.search(r'==+\s*Transfers',t) if 'List' not in p['title'] else re.search(r'\{\|',t); i=m.start() if m else 0
    print(t[i:i+1800])
