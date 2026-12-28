"""By hand: which sources answer from GitHub (prices, player details, old prices). Prints only names, sizes and samples, never a key."""
import json, urllib.request, urllib.error
UA = {"User-Agent": "Mozilla/5.0 (compatible; tennis-hub/1.0; +https://github.com/pzacsweeps/tennis-hub)", "Accept": "application/json, text/html, */*"}
def t(name, url, n=700, f=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r: b = r.read(); print("OK ", name, r.status, r.headers.get("Content-Type"), len(b)); s = f(b) if f else b[:n].decode("utf8", "replace"); print("    ", str(s)[:n].replace("\n", " "))
    except urllib.error.HTTPError as e: print("NO ", name, e.code, e.read()[:100])
    except Exception as e: print("NO ", name, type(e).__name__, str(e)[:120])
def kam(b):
    d = json.loads(b); E = d.get("events", []); return len(E), [(e["event"]["name"], e["event"].get("group"), e["event"].get("start"), [[(o.get("label"), o.get("odds")) for o in x.get("outcomes", [])] for x in e.get("betOffers", [])][:2]) for e in E if "United" in json.dumps(e)][:6], sorted({e["event"].get("group", "") for e in E})[:40]
for h in ("eu-offering-api.kambicdn.com", "eu-offering.kambicdn.org", "eu1.offering-api.kambicdn.com"):
    for o in ("ub", "ubuk", "888"): t(f"kambi {h} {o}", f"https://{h}/offering/v2018/{o}/listView/tennis.json?lang=en_GB&market=GB&client_id=2&channel_id=1&useCombined=true", 2500, kam)
t("bovada", "https://www.bovada.lv/services/sports/event/coupon/events/A/description/tennis?lang=en&preMatchOnly=true", 2500, lambda b: [(x["path"][0]["description"], [(e["description"], [[(o["description"], o["price"]["decimal"]) for o in m["outcomes"]] for g in e["displayGroups"] for m in g["markets"]][:3]) for e in x["events"]][:5]) for x in json.loads(b)][:6])
for y in ("2026/2026.xlsx", "2026w/2026.xlsx", "2026/2026.zip"): t("tennis-data " + y, "http://www.tennis-data.co.uk/" + y, 100)
t("atp hero", "https://www.atptour.com/en/-/www/players/hero/s0h2?v=1")
t("atp page", "https://www.atptour.com/en/players/alexander-shevchenko/s0h2/overview", 200)
t("wta player", "https://api.wtatennis.com/tennis/players/324166/")
t("wta ranked", "https://api.wtatennis.com/tennis/players/ranked?page=0&pageSize=5&type=rankSingles&sort=asc&metric=SINGLES")
t("rg", "https://www.rolandgarros.com/en-us/players", 200)
t("espn athletes", "https://sports.core.api.espn.com/v2/sports/tennis/leagues/atp/athletes?limit=3")
t("espn athlete", "https://sports.core.api.espn.com/v2/sports/tennis/leagues/atp/athletes/3623", 1500)
t("wikidata", "https://query.wikidata.org/sparql?format=json&query=SELECT%20(COUNT(*)%20AS%20%3Fn)%20WHERE%20%7B%3Fp%20wdt%3AP536%20%3Fa.%20%3Fp%20wdt%3AP2048%20%3Fh%7D")
t("tennisabstract", "https://www.tennisabstract.com/cgi-bin/player-classic.cgi?p=AlexanderShevchenko", 1500)
