import sys, json, collections
sys.path.insert(0,"scripts"); from live import get
for t,d in (("atp","20261106"),("atp","20261017"),("wta","20261017"),("atp","20260104"),("wta","20260104"),("atp","20260828")):
    for e in get(f"https://site.api.espn.com/apis/site/v2/sports/tennis/{t}/scoreboard",dates=d,limit=300).get("events",[]):
        for g in e.get("groupings",[]):
            if g["grouping"]["slug"] not in ("mens-singles","womens-singles"): continue
            C=g["competitions"]; print("##",t,d,e["id"],e["name"],"|",(e.get("venue") or {}).get("displayName"),"|",g["grouping"]["slug"],len(C),dict(collections.Counter(((c.get("round") or {}).get("displayName"),c["status"]["type"]["name"]) for c in C)))
            c=C[-1]; print("   ",[(x["athlete"]["displayName"],(x["athlete"].get("flag") or {}).get("href","")[-8:],x.get("winner"),x.get("linescores")) for x in c["competitors"]][:2] if t=="atp" and d!="20260828" else "")
