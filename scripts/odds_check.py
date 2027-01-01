import urllib.request as U,json,collections
g=lambda p:json.load(U.urlopen(U.Request('https://pzacsweeps.github.io/tennis-hub/data/'+p,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))
en=g('entries.json');N={p[0]:p[1] for p in g('players.json')}
for i,k in enumerate(en['e']):
    if k[:3] in('wta','125') and 'United' not in k:
        c=collections.Counter(x[1] for L in en['p'].values() for x in L if x[0]==i);print('QY',k,dict(c),'out',[N.get(p) for p,L in en['out'].items() if i in L])
