import urllib.request as U,json,time
g=lambda p: json.loads(U.urlopen(U.Request('https://pzacsweeps.github.io/tennis-hub/data/'+p+'?z=%d'%time.time(),headers={'User-Agent':'x'}),timeout=30).read())
l=g('live.json'); L=l['matches']; print('LV',l['at'],len(L),'without event',sum(not m.get('ev') for m in L))
for m in L[:9]: print('LV',m['day'],m['utc'],m['an'],m['bn'],m['ev'],m['evn'],m['lv'],m['r'],m.get('cur'))
print('LV US',[e[1] for e in g('events.json') if e[1].lower()=='us open'][:3])
for k in ('dlive.json','dbl.json'):
    try: x=g(k); print('LV',k,str(x)[:300])
    except Exception as e: print('LV',k,e)
css=U.urlopen('https://pzacsweeps.github.io/tennis-hub/style.css?z=%d'%time.time()).read().decode(); print('LV css','@media all{.h2g' in css)
