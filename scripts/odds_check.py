import urllib.request, json, time
def g(u, h={}, n=1500):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "tennis-hub/1.0 (https://github.com/pzacsweeps/tennis-hub)", "Accept": "*/*", **h}), timeout=30); b = r.read(); print("OK", u, r.status, len(b), r.headers.get("content-type"), "|", b[:n].decode("utf8", "replace").replace("\n", " ")); return b
    except Exception as e: print("NO", u, e, getattr(e, "read", lambda: b"")()[:200]); return b""
W = "https://api.wtatennis.com/tennis/"
b = g(W + "tournaments/806/2026/matches?states=C", n=1800)
try:
    L = json.loads(b)["matches"]; print(len(L), {m.get("DrawMatchType") for m in L}, json.dumps(L[0])[:1500]); i = next(m for m in L if m.get("DrawMatchType") == "S")["MatchID"]; time.sleep(1); g(W + f"tournaments/806/2026/matches/{i}/stats", n=2500); d = next(m for m in L if m.get("DrawMatchType") == "D"); print(json.dumps(d)[:1500]); time.sleep(1); g(W + f"tournaments/806/2026/matches/{d['MatchID']}/stats", n=700)
except Exception as e: print("parse", e)
time.sleep(1); g(W + "tournaments/?page=0&pageSize=5&excludeLevels=ITF&from=2026-06-01&to=2026-12-31", n=1200)
for p in ("players/324166", "players/324166/", "players/ranked?page=0&pageSize=3&type=rankSingles&sort=asc&metric=SINGLES&at=2026-12-21"): time.sleep(1); g(W + p, n=1200)
g("https://www.wtatennis.com/robots.txt", n=1500); g("https://api.wtatennis.com/robots.txt", n=500)
for l in ("eng.1", "esp.1", "ita.1", "ger.1", "fra.1"): g(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{l}/injuries", n=900)
g("https://cf.biwenger.com/robots.txt", n=300)
for l in ("la-liga", "premier-league", "serie-a", "bundesliga", "ligue-1"):
    b = g(f"https://cf.biwenger.com/api/v2/competitions/{l}/data?lang=en&score=1", n=200)
    try:
        P = json.loads(b)["data"]["players"].values(); T = json.loads(b)["data"]["teams"]; import collections; print(l, collections.Counter(p["status"] for p in P), len(T), [(p["name"], p["teamID"], p["status"], p.get("statusInfo")) for p in P if p["status"] != "ok"][:12])
    except Exception as e: print("parse", e)
g("http://www.tennis-data.co.uk/robots.txt", n=300); g("http://www.tennis-data.co.uk/alldata.php", n=200); g("http://www.tennis-data.co.uk/2026/2026.xlsx", n=4); g("http://www.tennis-data.co.uk/2026w/2026.xlsx", n=4); g("http://www.tennis-data.co.uk/notes.txt", n=3500)
g("https://stats.tennismylife.org/robots.txt", n=400); g("https://stats.tennismylife.org/tennis-match-database", n=300)
