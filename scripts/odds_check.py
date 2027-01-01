import urllib.request as U,time,json,os
def q(u):
    try: return json.load(U.urlopen(U.Request(u,headers={'User-Agent':'tennis-hub (github.com/pzacsweeps/tennis-hub)'}),timeout=30))
    except Exception as e: return str(e)[:80]
C=[x for x in json.load(open('state/calendar.json')) if x[0][0]=='w' and x[1]<='2027-03-20']
for k,s,e,_ in C:
    no=k.split('-',1)[1]
    if not no.isdigit(): print('PF',k,s,'no number');continue
    d=q(f'https://api.wtatennis.com/tennis/tournaments/{no}/{s[:4]}/players');time.sleep(2)
    if isinstance(d,str): print('PF',k,s,d);continue
    print('PF',k,s,[(v['eventTypeCode'],len(v['eventPlayers']),sorted({p['entryType'] for p in v['eventPlayers']}),[p['players'][0]['fullName'] for p in v['eventPlayers'][:3]]) for v in d.get('events',[])])
d=q('https://api.wtatennis.com/tennis/tournaments/800/2026/players');print('PF last',[(v['eventTypeCode'],len(v['eventPlayers'])) for v in d['events']]);print('PF ex',json.dumps(d['events'][0]['eventPlayers'][0]), [k for k in d if k!='events'])
