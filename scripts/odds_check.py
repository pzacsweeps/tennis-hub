"""By hand: which sources answer from GitHub (prices, player details, old prices). Prints only names, sizes and samples, never a key."""
import json, urllib.request, urllib.error
UA = {"User-Agent": "Mozilla/5.0 (compatible; tennis-hub/1.0; +https://github.com/pzacsweeps/tennis-hub)", "Accept": "application/json, text/html, */*"}
def t(name, url, n=700, f=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r: b = r.read(); print("OK ", name, r.status, r.headers.get("Content-Type"), len(b)); s = f(b) if f else b[:n].decode("utf8", "replace"); print("    ", str(s)[:n].replace("\n", " "))
    except urllib.error.HTTPError as e: print("NO ", name, e.code, e.read()[:100])
    except Exception as e: print("NO ", name, type(e).__name__, str(e)[:120])
import re, collections
def wim(b):
    P = json.loads(b)["players"]; S = [p for p in P if p["last_name"].upper() in ("SINNER", "SHEVCHENKO", "SHELTON", "DJOKOVIC", "ALCARAZ", "ZVEREV", "RYBAKINA", "GAUFF", "SABALENKA", "PRIZMIC")]
    return len(P), {g: [sum(bool(p[k].strip()) for p in P if p["gender"] == g and p["id"][:3] in ("atp", "wta")) for k in ("height", "weight", "plays", "id")] for g in "MF"}, collections.Counter(p["plays"] for p in P).most_common(12), [(p["id"], p["tv_name"], p["height"], p["weight"], p["plays"], p["birth_date"]) for p in S]
for y in ("2026", "2025", "2024"): t("wimbledon " + y, f"https://www.wimbledon.com/en_GB/scores/feeds/{y}/players/players.json", 5000, wim)
def rg(b):
    x = b.decode(); a = re.search(r"window.__NUXT__=\(function\(([^)]*)\)", x); return len(a.group(1)) if a else None, x[-6000:][:200], [x[m.start() - 500:m.start() + 900] for m in list(re.finditer("weight:", x))[:2]], re.findall(r'hand:"[^"]*"|height:"[^"]*"|weight:"[^"]*"', x)[:20]
t("rg player", "https://www.rolandgarros.com/en-us/players/39723-j.sinner", 6000, rg)
for y in ("2026", "2025"): t("usopen " + y, f"https://www.usopen.org/en_US/scores/feeds/{y}/players/players.json", 5000, wim)
t("ao", "https://prod-scores-api.ausopen.com/players", 2500)
t("wiki", "https://en.wikipedia.org/w/api.php?action=query&prop=revisions&rvprop=content&rvslots=main&format=json&formatversion=2&titles=Jannik_Sinner|Alexander_Shevchenko_(tennis)|Mirra_Andreeva|Ben_Shelton", 5000, lambda b: [(p["title"], re.findall(r"\|\s*(?:plays|height|turnedpro|weight)\s*=.*", p["revisions"][0]["slots"]["main"]["content"])) for p in json.loads(b)["query"]["pages"]])
