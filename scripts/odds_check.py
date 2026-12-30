import json,urllib.request as U,urllib.parse as P,re,time
def g(**q):
    time.sleep(1.2); q.update(format='json',formatversion=2); return json.loads(U.urlopen(U.Request('https://en.wikipedia.org/w/api.php?'+P.urlencode(q),headers={'User-Agent':'tennis-hub/1.0 (https://github.com/pzacsweeps/tennis-hub)'}),timeout=40).read())
A={}
for c in ['2027 ATP Tour','2027 WTA Tour','2027 ATP Challenger Tour','2027 WTA 125 tournaments','2027 WTA 125','2027 Australian Open','January 2027 in tennis','2027 in tennis','2027 United Cup']:
    r=g(action='query',list='categorymembers',cmtitle='Category:'+c,cmlimit=200)['query']['categorymembers']; print('##',c,len(r),[x['title'] for x in r][:60])
for t in ['2027 Brisbane International','2027 Brisbane International – Men\'s singles','2027 Hong Kong Tennis Open','2027 Bank of China Hong Kong Tennis Open','2027 ASB Classic','2027 Adelaide International','2027 Hobart International','2027 Australian Open','2027 Australian Open – Men\'s singles','2027 United Cup','2027 Canberra Tennis International','2027 Bengaluru Open']:
    try: w=g(action='parse',page=t,prop='wikitext',redirects=1)['parse']['wikitext']
    except Exception as e: print('--',t,'none'); continue
    H=re.findall(r'^=+.*?=+\s*$',w,re.M); print('@@',t,len(w),H[:25]); 
    m=re.search(r'^=+[^=\n]*(?:entrant|entry list|seeds|player)[^=\n]*=+',w,re.M|re.I); 
    if m: print(w[m.start():m.start()+1500])
