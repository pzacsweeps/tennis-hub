import urllib.request, json, re, time
def g(u):
    time.sleep(.4)
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"tennis-hub/1.0 (https://github.com/pzacsweeps/tennis-hub)"}),timeout=30) as r: return r.status,r.read().decode("utf8","replace")
    except Exception as e: return str(e)[:80],""
for h in ("www.wimbledon.com","www.usopen.org"):
    s,x=g(f"https://{h}/robots.txt"); print("##robots",h,s,x[:700].replace("\n"," | "))
for y in (2026,2025,2024,2022):
    for b,ids in ((f"https://www.wimbledon.com/en_GB/scores/feeds/{y}/matches/complete/",("2101","2601")),(f"https://www.usopen.org/en_US/scores/feeds/{y}/matches/complete/",("3101","3601"))):
        for i in ids:
            s,x=g(b+i+".json"); print("##",y,b.split("/")[2],i,s,len(x))
            if x and y==2026:
                d=json.loads(x)["matches"][0]; print({k:(v if not isinstance(v,(list,dict)) else type(v).__name__) for k,v in d.items()}); print(json.dumps(d.get("base_stats") or d.get("stats") or {})[:900]); print(json.dumps(d.get("team1"))[:500])
s,x=g("https://site.api.espn.com/apis/site/v2/sports/tennis/atp/scoreboard?dates=20261105&limit=300")
for e in json.loads(x)["events"]:
    for gr in e.get("groupings",[]):
        if gr["grouping"]["slug"]=="mens-doubles":
            c=gr["competitions"][0]; print("##espn",e["id"],c["id"],list(c.keys()),list(c["competitors"][0].keys()),str(c["competitors"][0].get("statistics"))[:300]); u=f"https://sports.core.api.espn.com/v2/sports/tennis/leagues/atp/events/{e['id']}/competitions/{c['id']}"; s,y=g(u); print(s,y[:1500]); 
            for r in re.findall(r'"(http[^"]*statistics[^"]*)"',y)[:2]: s,z=g(r.replace("http:","https:")); print(r,s,z[:800])
            break
    else: continue
    break
