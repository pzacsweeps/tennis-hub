import urllib.request as U,json
g=lambda p:U.urlopen(U.Request('https://pzacsweeps.github.io/tennis-hub/'+p,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read().decode()
a=g('app.js');print('UV app','liveScores' in a,'nowon' in a)
for i in ('a2027-9900','w2027-9900','w2027-800'):
    try: e=json.loads(g(f'data/e/{i}.json'));print('UV',i,[(e['pl'][m[0]][0],e['pl'][m[1]][0],m[2],m[3],m[4]) for m in e['m'] if m[3]])
    except Exception as x: print('UV',i,x)
d=json.loads(g('data/days.json'))['days'];print('UV days',d[-2:])
l=json.loads(g('data/live.json'));print('UV live',l['at'],[(m['an'],m['bn']) for m in l['matches'] if m['day']=='2027-01-01' and m.get('evn')=='United Cup'])
for p in ('ap0hw','w216081'): print('UV p',json.loads(g(f'data/p/{p}.json'))['m'][0][:14])
