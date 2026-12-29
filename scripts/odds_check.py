"""By hand: what other sources have."""
import json, os, re, sys, time, collections, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from live import get, safe
B = "https://eu1.offering-api.kambicdn.com/offering/v2018/ub/"; q = dict(lang="en_GB", market="GB")
for l in ("england/premier_league", "spain/la_liga", "italy/serie_a", "germany/bundesliga", "france/ligue_1"):
    x = safe(get, B + f"listView/football/{l}.json", client_id=2, channel_id=1, useCombined="true", **q) or {"events": []}; E = [e["event"] for e in x["events"]]
    print("KAMBI", l, len(E), [(e.get("homeName"), e.get("awayName"), e["start"][:16]) for e in E][:30])
    if E and l in ("germany/bundesliga", "england/premier_league"):
        d = safe(get, B + f"betoffer/event/{E[0]['id']}.json", **q) or {}
        C = collections.OrderedDict()
        for b in d.get("betOffers", []): C.setdefault(b["criterion"]["englishLabel"], []).append([(o.get("type"), o.get("label"), o.get("line"), o.get("odds")) for o in b["outcomes"]][:6])
        for k, v in C.items(): print("  M", k, "|", len(v), json.dumps(v[:2])[:260])
for p in ("2026–27 Premier League", "2026–27 La Liga", "2026–27 Serie A", "2026–27 Bundesliga", "2026–27 Ligue 1"):
    t = safe(get, "https://en.wikipedia.org/w/api.php", action="parse", page=p, prop="wikitext", format="json", formatversion=2, redirects=1)
    w = t["parse"]["wikitext"] if t else ""; i = re.search(r"==+ *(Personnel|Managers|Personnel and [a-z]+)[^=]*==+", w)
    print("WIKI", p, len(w), i and i[0]); j = i.start() if i else 0; print(w[j:j + 2500].replace("\n", " ⏎ ") if i else re.findall(r"\n==+[^=\n]+==+", w)[:30])
for t, d in (("atp", "20260512"), ("wta", "20261110"), ("atp", "20240515")):
    s = safe(get, f"https://site.api.espn.com/apis/site/v2/sports/tennis/{t}/scoreboard", dates=d, limit=300) or {}
    for e in s.get("events", []):
        for g in e.get("groupings", []):
            c = g["competitions"]; print("ESPN", t, d, e["name"], e["date"], g["grouping"]["slug"], len(c), collections.Counter(x["date"][:10] for x in c).most_common(20), json.dumps(c[0])[:700] if c and t == "atp" and d == "20260512" else "")
