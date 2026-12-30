import json,urllib.request as U
def g(u):
    try: return json.loads(U.urlopen(U.Request(u,headers={'User-Agent':'stats-hub/1.0'}),timeout=60).read())
    except Exception as e: return {'err':str(e)}
B='https://site.api.espn.com/apis/site/v2/sports/'
d=g(B+'basketball/nba/teams/bos/roster'); print('nba',list(d),len(d.get('athletes',[])),json.dumps(d['athletes'][0])[:500])
d=g(B+'football/nfl/teams/kc/roster'); print('nfl',list(d),[(x.get('position'),len(x['items'])) for x in d['athletes']],json.dumps(d['athletes'][0]['items'][0])[:900])
for l in ('eng.1','esp.1'):
    t=g(B+f'soccer/{l}/teams?limit=40'); T=t['sports'][0]['leagues'][0]['teams']; print(l,len(T),[(x['team']['id'],x['team']['displayName']) for x in T])
d=g(B+'soccer/eng.1/teams/359/roster'); print(list(d),[(a['id'],a['displayName']) for a in d.get('athletes',[])][:40]); print(json.dumps(d['athletes'][0])[:600])
