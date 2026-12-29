import sys, re, json, time, collections
sys.path.insert(0, "scripts"); from live import get, safe
A = "https://en.wikipedia.org/w/api.php"
r = get(A, action="query", list="search", srsearch='intitle:"doubles" intitle:"rankings" ATP current', srnamespace="10", srlimit=10, format="json"); print([(x["title"], x["timestamp"]) for x in r["query"]["search"]])
r = get(A, action="query", list="search", srsearch='ATP individual doubles rankings current template', srnamespace="10", srlimit=10, format="json"); print([(x["title"], x["timestamp"]) for x in r["query"]["search"]])
t = get(A, action="parse", page="ATP rankings", prop="wikitext|templates", format="json", formatversion=2)["parse"]; print([x["title"] for x in t["templates"] if "ank" in x["title"]]); w = t["wikitext"]; i = w.find("oubles"); print([m.start() for m in re.finditer("oubles", w)][:10], w[i-200:i+800])
for p in ("Template:Current Men's Doubles ATP rankings", "Template:Current ATP individual doubles rankings", "Template:Current Men's Doubles ATP Rankings", "Template:ATP Tour individual doubles rankings"):
    x = safe(get, A, action="parse", page=p, prop="wikitext", format="json", formatversion=2, redirects=1); print(p, x and x.get("parse", {}).get("wikitext", "")[:900])
B = "https://eu1.offering-api.kambicdn.com/offering/v2018/ub/"
L = [e["event"] for e in get(B + "listView/tennis.json", client_id=2, channel_id=1, useCombined="true", lang="en_GB", market="GB")["events"]]
print("KAMBI", len(L), collections.Counter(" / ".join(p["englishName"] for p in e["path"]) for e in L)); print([(e["name"], e["start"]) for e in L if "/" in e["name"]][:10])
W = "https://api.wtatennis.com/tennis/"; ex = []
for i in (904, 1049, 905, 609):
    for m in get(W + f"tournaments/{i}/2026/matches", states="C")["matches"]:
        if re.search(r"ret|w/?o|def|walk", m["ResultString"] or "", re.I): ex.append((m["ResultString"], m["Message"], m["Winner"], m["ScoreString"], m["MatchState"]))
    time.sleep(.5)
print(len(ex), ex[:14])
