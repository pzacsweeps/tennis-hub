import urllib.request as U,json
g=lambda p:json.load(U.urlopen(U.Request('https://pzacsweeps.github.io/tennis-hub/'+p,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))
e=g('data/e/w2027-800.json');print('QZ',[(r,len([x for x in L if x is not None])) for r,L in e['qd']],e.get('qp'),e.get('mp'),[(r,len(L)) for r,L in e['md']])
n=g('data/next.json');print('QZ without page',[x[0] for x in n if not x[7]]); b=[x for x in n if 'Biob' in x[0]][0];print('QZ',b[:8]);k=b[7];
for q in (k,k.replace('2026','2027')):
    try: print('QZ',q,g(f'data/e/{q}.json')['n'])
    except Exception as x: print('QZ',q,x)
en=g('data/entries.json');import collections
c=collections.Counter((en['e'][x[0]],x[1]) for L in en['p'].values() for x in L)
for k,v in sorted(c.items()):print('QZ entries',k,v)
a=U.urlopen('https://pzacsweeps.github.io/tennis-hub/app.js').read().decode();print('QZ app','entryBox' in a, "box('Men'" in a)
