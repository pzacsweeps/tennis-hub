import urllib.request as U,json
def g(u):
    try: return json.load(U.urlopen(U.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))
    except Exception as e: print('UC ERR',u,e); return {}
B='https://pzacsweeps.github.io/tennis-hub/data/'
l=g(B+'live.json');print('UC live at',l.get('at'),len(l['matches']))
for m in l['matches']:
    if 'United' in str(m.get('evn')): print('UC L',{k:m[k] for k in m if k not in('cur','odds','books')})
for i in ('a2027-9900','w2027-9900'):
    e=g(B+f'e/{i}.json')
    if e: print('UC page',i,len(e['m']),[x for x in e['m'] if x[3]][:12],e.get('b'))
for t in ('atp','wta'):
  for d in ('20261231','20270101','20270102'):
    x=g(f'https://site.api.espn.com/apis/site/v2/sports/tennis/{t}/scoreboard?dates={d}&limit=300')
    for e in x.get('events',[]):
        for gr in e.get('groupings',[]):
            for c in gr['competitions']:
                if c['date'][:10]<='2027-01-02': print('UC E',t,d,e['name'],gr['grouping']['displayName'],c['date'],c['status']['type']['name'],[(a.get('athlete',{}).get('displayName') or a.get('team',{}).get('displayName'),a.get('winner'),[s.get('value') for s in a.get('linescores',[])]) for a in c['competitors']])
