"""Prices of Unibet for the next matches of the five leagues, and the managers (season pages of Wikipedia).
python3 scripts/odds.py read raw.json    reads both
python3 scripts/odds.py merge raw.json   writes them into data/{league}.json and data/{league}_o.json (player prices); the first price of every line stays in state/odds.json"""
import difflib, json, os, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = "https://eu1.offering-api.kambicdn.com/offering/v2018/ub/"; Q = dict(lang="en_GB", market="GB")
LG = {"epl": ("england/premier_league", "2026–27 Premier League"), "liga": ("spain/la_liga", "2026–27 La Liga"), "seriea": ("italy/serie_a", "2026–27 Serie A"), "bund": ("germany/bundesliga", "2026–27 Bundesliga"), "ligue1": ("france/ligue_1", "2026–27 Ligue 1")}
OPTA = " (Settled using Opta data)"; PM = {"Player's shots" + OPTA: "shots", "Player's shots on target" + OPTA: "sot", "To Score": "goals", "To give an assist" + OPTA: "assists", "To score or give an assist" + OPTA: "gai", "To Get a Card": "cards", "Player's fouls conceded" + OPTA: "fouls_committed"}


def get(url, **q):
    for n in range(4):
        if "wikipedia" in url: time.sleep(1.5)
        try:
            with urllib.request.urlopen(urllib.request.Request(url + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "soccer-hub/1.0 (https://github.com/pzacsweeps/soccer-hub)", "Accept": "application/json"}), timeout=30) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 or n == 3: raise
            time.sleep(20 * (n + 1))


def markets(offers, home, away):
    z, pl, tot = {}, {}, {}
    for b in offers:
        l = b["criterion"]["englishLabel"].replace("’", "'"); O = [x for x in b["outcomes"] if x.get("odds") and x.get("status", "OPEN") == "OPEN"]; o = {x["type"]: x for x in O}; p = lambda x: round(x["odds"] / 1000, 2); g = lambda *k: [p(o[i]) for i in k] if all(i in o for i in k) else None
        three = ("OT_ONE", "OT_CROSS", "OT_TWO")
        if l == "Full Time": z["w"] = g(*three)
        elif l == "Half Time": z["h1"] = g(*three)
        elif l == "Double Chance": z["dc"] = g("OT_ONE_OR_CROSS", "OT_ONE_OR_TWO", "OT_CROSS_OR_TWO")
        elif l == "Draw No Bet": z["dnb"] = g("OT_ONE", "OT_TWO")
        elif l == "Both Teams To Score": z["b"] = g("OT_YES", "OT_NO")
        elif l == "Asian Handicap" and len(O) == 2 and O[0].get("line") is not None and abs(O[0]["line"]) % 1000 == 500: tot.setdefault("ah", []).append([O[0]["line"] / 1000, p(O[0]), p(O[1])] if O[0]["label"] == home else [O[1]["line"] / 1000, p(O[1]), p(O[0])])
        elif {"OT_OVER", "OT_UNDER"} <= o.keys():
            n = l.replace(OPTA, ""); k = {"Total Goals": "o", "Total Corners": "co", "Total Cards": "cd", "Total Shots on Target": "st", f"Total Goals by {home}": "hg", f"Total Goals by {away}": "ag", "Total Goals - 1st Half": "g1", f"Total Corners by {home}": "hc2", f"Total Corners by {away}": "ac2", f"Total Shots by {home}": "hs2", f"Total Shots by {away}": "as2"}.get(n)
            if k: tot.setdefault(k, []).append([o["OT_OVER"]["line"] / 1000, *g("OT_OVER", "OT_UNDER")])
        if l in PM:
            for x in O:
                n = x.get("participant") or (x["label"] if x["label"] not in ("Yes", "No", "Over", "Under") else None)
                if n and x["type"] in ("OT_YES", "OT_OVER", "OT_UNTYPED"): pl.setdefault(n, {}).setdefault(PM[l], []).append([.5 if x["type"] != "OT_OVER" else x["line"] / 1000, p(x)])
    for k, v in tot.items():
        v.sort(); z[k] = {str(a): [b, c] for a, b, c in v if a in (1.5, 2.5, 3.5)} if k == "o" else {str(a): [b, c] for a, b, c in v} if k != "ah" else min(v, key=lambda x: abs(x[1] - x[2]))
    for v in pl.values():
        for x in v.values(): x.sort()
    return {k: v for k, v in z.items() if v}, pl


def managers(w):
    """team -> [manager, country code of the source], from the table "Personnel and ..." """
    i = re.search(r"==+ *Personnel[^=]*==+", w); w = w[i.end():]; w = w[w.index("{|"):]; w = w[:re.search(r"\n\|\}(?!\})", w).start()]; w = re.sub(r"<ref[^>/]*/>|<ref.*?</ref>|<!--.*?-->", "", w, flags=re.S); rows = re.split(r"\n\|-[^\n]*", w); col = None; out = {}
    head = [re.sub(r"^.*\|", "", h).strip() for r in rows[:3] for h in re.findall(r"^!([^\n]*)", r, re.M)]; col = head.index("Manager")
    for r in rows:
        c = [x for x in re.split(r"\n\|(?!\})", "\n" + r.strip()) if x.strip()]; c = [re.sub(r"^[^|\[{]*(?:data-sort-value|nowrap|align|style|scope|rowspan)[^|]*\|", "", x.strip()) for x in c]
        if len(c) <= col or c[0].startswith("!"): continue
        txt = lambda s: re.sub(r"\{\{sortname\|([^|}]*)\|([^|}]*)[^}]*\}\}", r"\1 \2", s, flags=re.I)
        cl = lambda s: re.sub(r"\s+", " ", re.sub(r"[{}]|''+|nobreak\||nowrap\||\((?:interim|caretaker)[^)]*\)", "", re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", re.sub(r"\{\{(?:flagicon|#invoke:flag\|icon)[^}]*\}\}", "", txt(s), flags=re.I)))).strip()
        f = re.search(r"(?:flagicon|flag\|icon)\|([A-Za-z ]+)", c[col], re.I); n = cl(re.split(r"<br|<small", c[col])[0]); t = cl(c[0])
        if t and n and len(n) < 40: out[t] = [n, f and f[1].strip()]
    return out


def read(path):
    out = {}
    for k, (kb, wk) in LG.items():
        L, W = [], {}
        try:
            for e in get(B + f"listView/football/{kb}.json", client_id=2, channel_id=1, useCombined="true", **Q)["events"]:
                e = e["event"]
                if e["state"] != "NOT_STARTED": continue
                try: d = get(B + f"betoffer/event/{e['id']}.json", includeParticipants="true", **Q)
                except Exception as x: print("  skipped", e["name"], x); continue
                m, pl = markets(d["betOffers"], e["homeName"], e["awayName"]); L.append([e["homeName"], e["awayName"], e["start"][:16] + "Z", m, pl]); time.sleep(.3)
        except Exception as x: print("  prices", k, type(x).__name__, x)
        try: W = managers(get("https://en.wikipedia.org/w/api.php", action="parse", page=wk, prop="wikitext", format="json", formatversion=2, redirects=1)["parse"]["wikitext"])
        except Exception as x: print("  managers", k, type(x).__name__, x)
        print(k, "prices", len(L), "with players", sum(bool(x[4]) for x in L), "managers", len(W)); out[k] = dict(f=L, m=W)
    json.dump(out, open(path, "w"), ensure_ascii=False, separators=(",", ":"))


nk = lambda s: re.sub(r"[^a-z ]", "", unicodedata.normalize("NFD", s.lower().replace("ß", "ss").replace("ø", "o").replace("ł", "l").replace("đ", "d").replace("ı", "i").replace("-", " ")).encode("ascii", "ignore").decode()).strip()
AL = {"tottenham": "spurs", "deportivo a coruna": "deportivo", "hellas verona": "verona", "psg": "paris saint germain", "ca osasuna": "osasuna", "gladbach": "borussia monchengladbach"}


def club(n, teams):
    """[short, abbreviation, full name, id] of a club from any spelling"""
    a = nk(n); a = AL.get(a, a); J = {"fc", "cf", "ac", "sc", "as", "afc", "sv", "tsg", "vfb", "vfl", "rc", "ogc", "aj", "real", "club", "de", "ssc", "stade", "olympique", "united", "city", "town", "us", "losc", "rcd", "ud", "cd"}
    f = lambda t: max(difflib.SequenceMatcher(None, a, nk(x)).ratio() + .5 * (a == nk(x)) + .3 * bool((set(a.split()) - J) & (set(nk(x).split()) - J)) for x in (t[0], t[2]))
    return max(range(len(teams)), key=lambda i: f(teams[i]))


def merge(path):
    raw = json.load(open(path)); sp = os.path.join(ROOT, "state", "odds.json"); os.makedirs(os.path.dirname(sp), exist_ok=True); ST = json.load(open(sp)) if os.path.exists(sp) else {}; now = time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()); live = set(); miss = []
    for k, r in raw.items():
        dp = os.path.join(ROOT, "data", k + ".json"); D = json.load(open(dp)); P = json.load(open(os.path.join(ROOT, "data", k + "_p.json"))); T = D["teams"]; po = {}; names = {}
        for i, p in P.items(): names.setdefault(p["t"], []).append((i, nk(p["n"])))
        for f in D["f"]: f[5] = None
        for h, a, start, m, pl in r["f"]:
            i, j = club(h, T), club(a, T); f = next((x for x in D["f"] if x[3] == i and x[4] == j), None)
            if not f: miss.append((k, h, a)); continue
            f[2] = start; f[1] = start[:10]; key = f"{T[i][3]}_{T[j][3]}"; live.add(key); F = ST.setdefault(key, {}); fst = lambda n, v: [F.setdefault(n, v), v]; q = {}
            for n, v in m.items():
                if n == "ah": q[n] = [v[0], fst(f"ah{v[0]}h", v[1]), fst(f"ah{v[0]}a", v[2])]
                elif isinstance(v, dict): q[n] = {l: [fst(f"{n}{l}o", x[0]), fst(f"{n}{l}u", x[1])] for l, x in v.items()}
                else: q[n] = [fst(f"{n}{c}", x) for c, x in enumerate(v)]
            f[5] = q; o = {}
            for n, v in pl.items():
                w = nk(n); c = [(p, z) for t in (T[i][0], T[j][0]) for p, z in names.get(t, [])]; hit = [p for p, z in c if z == w] or [p for p, z in c if set(w.split()) <= set(z.split()) or set(z.split()) <= set(w.split())] or [p for p, z in c if z.split()[-1:] == w.split()[-1:] and z[:1] == w[:1]]
                if len(hit) == 1: o[hit[0]] = v
            if o: po[key] = o
        for t in T: del t[4:]
        for n, v in r["m"].items(): T[club(n, T)][4:] = [v]
        D["odds"] = now if r["f"] else None; D["f"].sort(key=lambda f: (f[2] or f[1] + "T99")); json.dump(D, open(dp, "w"), separators=(",", ":"), ensure_ascii=False); json.dump(po, open(os.path.join(ROOT, "data", k + "_o.json"), "w"), separators=(",", ":"))
        print(k, "with prices", sum(bool(f[5]) for f in D["f"]), "players", sum(map(len, po.values())), "of", sum(len(x[4]) for x in r["f"]), "managers", sum(len(t) > 4 for t in T), "of", len(T))
    if any(r["f"] for r in raw.values()): ST = {k: v for k, v in ST.items() if k in live}
    json.dump(ST, open(sp, "w"), separators=(",", ":")); print("no fixture for", miss)


import zlib, base64
read("/tmp/raw.json"); b = base64.b64encode(zlib.compress(open("/tmp/raw.json", "rb").read(), 9)).decode()
for i in range(0, len(b), 4000): print("RAW", b[i:i + 4000])
