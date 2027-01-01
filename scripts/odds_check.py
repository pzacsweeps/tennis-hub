import urllib.request as U,json,re,html,time
def q(u,j=0):
    try:
        r=U.urlopen(U.Request(u,headers={'User-Agent':'tennis-hub (github.com/pzacsweeps/tennis-hub)'}),timeout=30);d=r.read().decode('utf8','replace');print('LT',r.status,len(d),u[:150]);return json.loads(d) if j else d
    except Exception as e: print('LT',u[:150],type(e).__name__,str(e)[:80])
    finally: time.sleep(3)
for s in ('https://www.livetennis.it','https://www.spaziotennis.com'):
    print('LT rob',(q(s+'/robots.txt') or '')[:1500].replace('\n','~'))
    r=q(s+'/wp-json/wp/v2/posts?search=entry%20list&per_page=20&_fields=id,date,link,title',1)
    for x in r or []: print('LT P',x['date'],x['title']['rendered'][:110],x['link'][:130])
f=q('https://www.livetennis.it/feed/'); 
for m in re.findall(r'<title>(.*?)</title>.*?<link>(.*?)</link>.*?<pubDate>(.*?)</pubDate>',f or '',re.S)[:25]: print('LT F',m[2],html.unescape(m[0])[:110],m[1][:110])
d=q('https://www.livetennis.it/post/457313/atp-500-rotterdam-dallas-e-atp-250-buenos-aires-la-situazione-aggiornata-md-e-qualificazioni/')
if d:
    b=re.sub(r'(?s)<(script|style).*?</\1>',' ',d); i=b.find('BUENOS AIRES'); t=html.unescape(re.sub('<[^>]+>','|',b[i-3000:i+30000])); print('LT TXT',re.sub(r'[\s|]*\|[\s|]*','|',t).replace('\n','~')[:6000]); print('LT HTML',b[i-200:i+1800].replace('\n','~'))
s=q('https://www.livetennis.it/?s=entry+list+challenger')
print('LT S',sorted(set(re.findall(r'href="(https://www.livetennis.it/post/[^"]+)"',s or '')))[:30])
