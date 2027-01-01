import urllib.request as U,json
g=lambda p:U.urlopen(U.Request('https://pzacsweeps.github.io/tennis-hub/'+p,headers={'User-Agent':'Mozilla/5.0'}),timeout=40).read().decode()
print('QV app','const nq' in g('app.js'))
for n in json.loads(g('data/next.json')):
    if n[4]<'2027-01-18': print('QV',n[0],n[1],n[15:],n[4])
print('QV',[(e[0],e[6],e[16:]) for e in json.loads(g('data/events.json')) if e[3]==2027])
