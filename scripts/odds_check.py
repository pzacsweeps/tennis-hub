import urllib.request as U,json,re,html,base64,gzip
u='https://www.spaziotennis.com/wp-json/wp/v2/posts?search=entry%20list&per_page=20&_fields=id,date,modified,link,title,content'
r=json.load(U.urlopen(U.Request(u,headers={'User-Agent':'tennis-hub (github.com/pzacsweeps/tennis-hub)'}),timeout=40))
b=base64.b64encode(gzip.compress(json.dumps(r).encode())).decode()
for i in range(0,len(b),8000): print('SZ',b[i:i+8000])
import time
for p in ('https://www.livetennis.it/','https://www.livetennis.it/post/477984/challenger-bengaluru-canberra-noumea-los-angeles-cile-e-nottingham-la-situazione-aggiornata-md-e-qualificazioni/','https://www.livetennis.it/post/477982/atp-250-brisbane-e-hong-kong-la-situazione-aggiornata-md-e-qualificazioni/','https://www.livetennis.it/post/477659/atp-250-adelaide-e-auckland-entry-list-md-tre-azzurri-in-tabellone/'):
    time.sleep(4); d=U.urlopen(U.Request(p,headers={'User-Agent':'tennis-hub (github.com/pzacsweeps/tennis-hub)'}),timeout=40).read(); b=base64.b64encode(gzip.compress(d)).decode()
    for i in range(0,len(b),8000): print('SL',p.split('/')[-2][:12] or 'home',b[i:i+8000])
