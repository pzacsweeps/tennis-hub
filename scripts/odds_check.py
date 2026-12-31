import urllib.request as U,json
g=lambda p:json.load(U.urlopen(U.Request('https://pzacsweeps.github.io/tennis-hub/data/'+p,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))
l=g('live.json');print('QL at',l['at'],len(l['matches']))
for m in l['matches']:
    if m.get('evn')!='United Cup':print('QL',m['day'],m.get('utc'),m.get('ev'),m.get('evn'),m.get('lv'),m.get('r'),m['an'],'v',m['bn'],m['a'],m['b'],'odds' if 'cur' in m else '')
for i in ('w2027-800','a2027-339','a2027-336','w2027-1049'):
    try:e=g(f'e/{i}.json');print('QL page',i,e['n'],[(r,len(x)) for r,x in e['qd']],[(r,len(x)) for r,x in e['md']],len(e['m']))
    except Exception as x:print('QL page',i,x)

import urllib.parse
for p in ('live.json','events.json','next.json','e/w2027-800.json','players.json','days.json','meta.json'):
    if p in('players.json','events.json'): continue
    print('QF',p,json.dumps(g(p),separators=(',',':')))
print('QF ev',json.dumps([e for e in g('events.json') if e[0]=='w2027-800']))
