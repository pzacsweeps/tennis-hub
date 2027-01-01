import urllib.request as U,json
g=lambda p:U.urlopen(U.Request('https://pzacsweeps.github.io/tennis-hub/data/'+p,headers={'User-Agent':'Mozilla/5.0'}),timeout=40).read().decode()
for p in ('live.json','next.json','events.json','meta.json','days.json'): print('QK',p,g(p))
for n in json.loads(g('next.json')):
    if n[7] and n[4]<'2027-01-06':
        k=f"{n[7][0]}2027-{n[7].split('-',1)[1]}"
        try: print('QK',f'e/{k}.json',g(f'e/{k}.json'))
        except Exception as x: print('QM',k,x)
