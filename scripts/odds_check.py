import sys, json, collections, time
sys.path.insert(0, "scripts"); from live import get, safe
S = "https://site.api.espn.com/apis/site/v2/sports/tennis/"
for t, d in (("atp", "20260512"), ("atp", "20130515"), ("wta", "20190515")):
    s = safe(get, S + f"{t}/scoreboard", dates=d, limit=300) or {}
    for e in s.get("events", []):
        for g in e.get("groupings", []):
            if "doubles" in g["grouping"]["slug"]:
                c = g["competitions"]; print("ESPN", d, e["id"], e["name"], e.get("major"), e["date"], e.get("endDate"), g["grouping"], len(c)); 
                if d == "20260512": print(json.dumps(c[-1])[:3500])
                else: print(json.dumps(c[-1].get("notes")), c[-1].get("round"), [json.dumps(x)[:500] for x in c[-1]["competitors"]])
                print(collections.Counter((x.get("round") or {}).get("displayName") for x in c), collections.Counter(x["status"]["type"]["name"] for x in c))
s = safe(get, S + "atp/scoreboard", dates="20270102", limit=300) or {}
for e in s.get("events", []): print("UP", e["id"], e["name"], e["date"], [(g["grouping"]["slug"], len(g["competitions"])) for g in e.get("groupings", [])])
for u in ("atp/rankings", "wta/rankings"):
    r = safe(get, S + u) or {}; print(u, [(x.get("name"), x.get("type"), len(x.get("ranks", []))) for x in r.get("rankings", [])])
r = safe(get, "https://api.wtatennis.com/tennis/players/ranked", page=0, pageSize=3, type="rankDoubles", sort="asc", metric="DOUBLES"); print(json.dumps(r)[:600])
W = "https://api.wtatennis.com/tennis/"; c = collections.Counter(); ex = []
for i in (904, 806, 1049, 905):
    for m in get(W + f"tournaments/{i}/2026/matches", states="C,F,S,U,P")["matches"]:
        c[(m["MatchState"], m["ScoreSys"], m["DrawMatchType"])] += 1
        if any(k in (m["ResultString"] or "").lower() for k in ("ret", "w/o", "wo", "def", "walk")): ex.append((m["ResultString"], m["Message"], m["MatchState"], m["Winner"], m["ScoreString"]))
    time.sleep(1)
print(c); print(ex[:12])
B = "https://eu1.offering-api.kambicdn.com/offering/v2018/ub/"
L = [e["event"] for e in get(B + "listView/tennis.json", client_id=2, channel_id=1, useCombined="true", lang="en_GB", market="GB")["events"]]
print("KAMBI", len(L), collections.Counter(" / ".join(p["englishName"] for p in e["path"]) for e in L)); print([(e["name"], e["start"]) for e in L if "/" in e["name"]][:10])
