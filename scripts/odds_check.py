"""By hand: shows what the bookmaker feeds have for the next matches."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from live import get
K = "https://eu1.offering-api.kambicdn.com/offering/v2018/ub/"
d = get(K + "listView/tennis.json", lang="en_GB", market="GB", client_id=2, channel_id=1, useCombined="true")
for e in d["events"]:
    if "Shevchenko" in e["event"]["name"]:
        print(json.dumps(e)[:3500])
        x = get(K + f"betoffer/event/{e['event']['id']}.json", lang="en_GB", market="GB")
        for b in x["betOffers"]: print(b["criterion"]["label"], "|", b["betOfferType"]["name"], "|", [(o.get("label"), o.get("participant"), o.get("odds"), o.get("line"), o.get("type"), o.get("status")) for o in b["outcomes"]][:8], b.get("tags"))
print({(tuple(p["englishName"] for p in e["event"]["path"])) for e in d["events"]})
b = get("https://www.bovada.lv/services/sports/event/coupon/events/A/description/tennis", lang="en", preMatchOnly="true")
for g in b:
    print([p["description"] for p in g["path"]], len(g["events"]))
    for e in g["events"]:
        if "Shevchenko" in e["description"]: print(json.dumps({k: v for k, v in e.items() if k != "displayGroups"})[:1500]); [print(m["description"], m["period"]["description"], [(o["description"], o["type"], o["price"]) for o in m["outcomes"]][:4]) for q in e["displayGroups"] for m in q["markets"]]
