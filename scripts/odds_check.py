import sys, re, json, time, collections
sys.path.insert(0, "scripts"); from live import get, safe
A = "https://en.wikipedia.org/w/api.php"
for p in ("Current tennis rankings", "Template:Current tennis rankings"):
    x = safe(get, A, action="parse", page=p, prop="wikitext|templates", format="json", formatversion=2, redirects=1); y = (x or {}).get("parse", {}); w = y.get("wikitext", ""); print(p, len(w), [t["title"] for t in y.get("templates", []) if "ank" in t["title"]][:20]); i = w.lower().find("doubles"); print(w[:700], "....", w[i-300:i+2500])
W = "https://api.wtatennis.com/tennis/"; ex = []
for i in (904, 1049, 905, 609):
    for m in get(W + f"tournaments/{i}/2026/matches", states="C")["matches"]:
        if re.search(r"\bret|w/?o\b|def\b|walk", m.get("ResultString") or "", re.I): ex.append((m["ResultString"], m.get("Message"), m["Winner"], m["ScoreString"], m["MatchState"], m.get("Reason")))
    time.sleep(.5)
print(len(ex), ex[:14])
