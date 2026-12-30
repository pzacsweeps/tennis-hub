import urllib.request as U,json
for d in ('sweepthebooks.com','pzacsweeps.com','sweepthebooks.net','sweepthebook.com'):
    t='com' if d.endswith('com') else 'net'
    try:
        r=json.loads(U.urlopen(f'https://rdap.verisign.com/{t}/v1/domain/{d}',timeout=20).read()); print('DOM',d,'TAKEN',[(e['eventAction'],e['eventDate'][:10]) for e in r['events']])
    except Exception as e: print('DOM',d,getattr(e,'code',e))
