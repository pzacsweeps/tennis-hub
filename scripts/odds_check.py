import urllib.request as U,json,re,time,urllib.parse as P
def q(u,j=0):
    try:
        r=U.urlopen(U.Request(u,headers={'User-Agent':'tennis-hub (github.com/pzacsweeps/tennis-hub)'}),timeout=30);d=r.read().decode('utf8','replace');print('UD',r.status,len(d),u[:140]);return json.loads(d) if j else d
    except Exception as e: print('UD',u[:140],type(e).__name__,str(e)[:80])
x=q('https://en.wikipedia.org/w/api.php?format=json&formatversion=2&action=parse&prop=wikitext|revid&page=2027%20United%20Cup',1)
if x:
    w=x['parse']['wikitext'];i=w.find('Croatia v');print('UD W',len(w));
    for m in list(re.finditer('TennisMatch|Tennis match|TeamTennis|DavisCup|Davis Cup|\\{\\{[A-Z][^|}\\n]{4,40}box',w))[:3]: print('UD at',m.start(),m[0])
    i=w.find('Group stage');i=w.find('===',i);print('UD RAW',w[i:i+5000].replace('\n','~'))
x=q('https://api.wtatennis.com/tennis/tournaments/?page=0&pageSize=60&excludeLevels=ITF&from=2026-12-28&to=2027-01-20',1)
for t in (x or {}).get('content',[]): print('UD T',t.get('tournamentGroup',{}).get('id'),t.get('title'),t.get('startDate'),t.get('year'),t.get('status'))
ids=[t['tournamentGroup']['id'] for t in (x or {}).get('content',[]) if 'nited' in (t.get('title') or '')]
for i in ids:
    for y in (2027,2026):
        d=q(f'https://api.wtatennis.com/tennis/tournaments/{i}/{y}/matches',1)
        if d:
            M=d.get('matches',[]);print('UD M',y,len(M))
            for m in M[:60] if y==2027 else M[:2]: print('UD m',json.dumps(m)[:900] if M.index(m)<3 else [m.get(k) for k in('MatchID','DrawMatchType','PlayerNameLastA','PlayerNameLastB','MatchState','ScoreString','Winner','MatchTimeStamp')])
for u in ('https://www.unitedcup.com/robots.txt','https://www.unitedcup.com/en/scores','https://www.protennislive.com/posting/2027/9900/op.pdf'):
    d=q(u); print('UD  ',re.sub(r'\s+',' ',(d or '')[:700]))
