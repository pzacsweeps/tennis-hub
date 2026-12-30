"""Height, weight, hand and backhand of the players, from the best source for each. Runs after build.py; seconds to spend is the only argument.
Men: the ATP list kept by TennisMyLife (ATP player codes), Wimbledon, Wikipedia; for the height two that agree beat the third. Women: the WTA's player pages, Wimbledon, Wikipedia.
Backhand: Wikipedia, Tennis Abstract (the ATP roster where they have none). Heights still missing: ESPN. What was found is kept in state/bio.json and written into data/."""
import datetime as dt, glob, html, json, os, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from live import ROOT, D, ST, plain, safe, get
END = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 150); TODAY = dt.date.today().isoformat(); F = os.path.join(ST, "bio.json")
B = json.load(open(F)) if os.path.exists(F) else {"wim": {}, "wta": {}, "wiki": {}, "ids": {}, "at": {}}
old = lambda k, days: B["at"].get(k, "") < (dt.date.today() - dt.timedelta(days)).isoformat()


def text(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; tennis-hub/1.0; +https://github.com/pzacsweeps/tennis-hub)"}), timeout=30) as r: return r.read().decode("utf8", "replace")


P = {}
for f in glob.glob(os.path.join(D, "p", "*.json")):
    d = json.load(open(f)); P[d["id"]] = d
RK = json.load(open(os.path.join(D, "rk.json"))); order = sorted(P, key=lambda i: (RK.get(i) or [9999])[0])
day = lambda s: dt.datetime.strptime(s, "%d %B %Y").strftime("%Y%m%d")
W = {}                                                                # women by name
for i, d in P.items():
    if i[0] == "w": W.setdefault(" ".join(sorted(plain(d["n"]).split())), []).append(i)


def woman(name, dob):
    """our id of a woman, by name and date of birth"""
    L = W.get(" ".join(sorted(plain(name).split())), []); L = [i for i in L if not P[i].get("dob") or not dob or P[i]["dob"][:4] == dob[:4]]
    if len(L) == 1: return L[0]
    if not dob or len(dob) < 8: return None                           # spelt differently ("Xinyu" and "Xin Yu"): same day of birth and a name in common
    j = lambda n: "".join(sorted(plain(n).replace(" ", ""))); w = set(plain(name).split())
    L = [i for i in P if i[0] == "w" and P[i].get("dob") == dob and (w & set(plain(P[i]["n"]).split()) or j(P[i]["n"]) == j(name))]
    return L[0] if len(L) == 1 else None


def wimbledon():
    n = 0
    for y in (dt.date.today().year, dt.date.today().year - 1):
        for p in json.loads(text(f"https://www.wimbledon.com/en_GB/scores/feeds/{y}/players/players.json"))["players"]:
            dob = safe(day, p["birth_date"]) if p["birth_date"].strip() not in ("", "N/A") else ""
            i = "a" + p["id"][3:].lower() if p["id"][:3] == "atp" else woman(p["first_name"] + " " + p["last_name"], dob or "") if p["id"][:3] == "wta" else None
            if i not in P or f"{i}|{y + 1}" in B["wim"]: continue
            h, w = re.search(r"/ ([\d.]+) metres", p["height"]), re.search(r"/ ([\d.]+) kilos", p["weight"]); q = B["wim"].get(i, {}) if y < dt.date.today().year else {}
            z = dict(ht=round(float(h[1]) * 100) if h else None, wt=round(float(w[1])) if w else None, hand={"r": "R", "l": "L"}.get(p["plays"][:1].lower()))
            B["wim"][i] = {k: q.get(k) or v for k, v in z.items()}; n += 1
    B["at"]["wim"] = TODAY; print("Wimbledon", n)


def atp():
    """ATP_Database.csv of github.com/Tennismylife/TML-Database: height and weight as on the ATP site"""
    import csv, io
    with urllib.request.urlopen("https://raw.githubusercontent.com/Tennismylife/TML-Database/master/ATP_Database.csv", timeout=60) as q: x = q.read().decode("latin-1")
    n = lambda v, lo, hi: int(float(v)) if re.match(r"[\d.]+$", v or "") and lo <= float(v) <= hi else None
    B["atp"] = {i: {"ht": h, "wt": w} for i, h, w in (("a" + p["id"].lower(), n(p["height"], 150, 220), n(p["weight"], 50, 130)) for p in csv.DictReader(io.StringIO(x))) if i in P and (h or w)}
    B["at"]["atp"] = TODAY; print("ATP list", len(B["atp"]))


def wta():
    if old("ids", 6):
        for pg in range(12):
            L = get("https://api.wtatennis.com/tennis/players/ranked", page=pg, pageSize=100, type="rankSingles", sort="asc", metric="SINGLES")
            for x in L:
                p = x["player"]; i = woman(p["fullName"], (p["dateOfBirth"] or "").replace("-", ""))
                if i: B["ids"][i] = p["id"]
            if len(L) < 100: break
            time.sleep(.5)
        B["at"]["ids"] = TODAY; print("WTA list", len(B["ids"]), "of the top 300 not found", [P[i]["n"] for i in order if i[0] == "w" and (RK.get(i) or [9999])[0] <= 300 and i not in B["ids"]][:40])
    n = 0
    slow = len(sys.argv) > 2; q = sorted(order, key=lambda i: bool(B["wiki"].get(i, {}).get("ht")))        # first the women whose height nobody else has
    for i in [i for i in q if i in B["ids"] and B["wta"].get(i, {}).get("at", "") < (dt.date.today() - dt.timedelta(120)).isoformat()]:
        if time.time() > END or n >= 40 and not slow: break                       # the WTA limits how fast its site may be read: a few each run, and stop when told to
        try: x = text(f"https://www.wtatennis.com/players/{B['ids'][i]}/{plain(P[i]['n']).replace(' ', '-')}")
        except urllib.error.HTTPError as e:
            if e.code == 429 and slow and time.time() + 90 < END: print("  WTA: wait", e.headers.get("Retry-After"), n, flush=True); time.sleep(max(60, min(600, int(e.headers.get("Retry-After") or 0)))); continue
            if e.code == 429: print("  WTA: enough for now", e.headers.get("Retry-After")); break
            continue
        except OSError: continue
        time.sleep(4 if slow else 2)
        f = lambda k: html.unescape((re.search(rf'info-title">{k}</h2>\s*<span[^>]*>([^<]*)<', x) or [0, ""])[1]).strip(); h = re.search(r"\((\d\.\d+)\s*m\)", f("Height"))
        B["wta"][i] = dict(ht=round(float(h[1]) * 100) if h else None, hand={"r": "R", "l": "L"}.get(f("Plays")[:1].lower()), at=TODAY); n += 1
    print("WTA pages", n, "of", len(B["ids"]))


def infobox(t):
    """height, weight, hand and backhand from the box of a Wikipedia page"""
    if not re.search(r"\{\{\s*Infobox tennis", t, re.I): return None
    f = lambda k: re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->|'''", "", (re.search(rf"^\s*\|\s*{k}\s*=(.*)", t, re.M | re.I) or [0, ""])[1], flags=re.S).strip()
    h, p = f("height"), f("plays").lower().replace("‑", "-").replace("–", "-"); ht = None
    a = re.search(r"\b([12][.,]\d\d?)\b", h); b = re.search(r"\b(1[4-9]\d|2[01]\d)\b(?!\d)", h); c = re.search(r"\b([4-7])\s*(?:\|ft\||ft|'|\|)[^\d]*(\d+(?:\.\d+)?)?", h) or re.search(r"ft\s*=\s*(\d)[^\d]*(\d+)?", h)
    if a: ht = round(float(a[1].replace(",", ".")) * 100)
    elif b: ht = int(b[1])
    elif c: ht = round((int(c[1]) * 12 + float(c[2] or 0)) * 2.54)
    bh = re.search(r"\b(one|single|two|double|1|2|both)[\s-]*hand(?:ed|s)?[\s-]*(?:both|back|on both)", p); q = re.search(r"\b(left|right)", p); dob = re.search(r"\|\s*(\d{4})\s*\|\s*(\d{1,2})\s*\|\s*(\d{1,2})", f("birth_date"))
    return dict(ht=ht if ht and 145 <= ht <= 220 else None, hand={"left": "L", "right": "R"}.get(q and q[1]), bh=(1 if bh[1] in ("one", "single", "1") else 2) if bh else None, dob="%s%02d%02d" % (dob[1], int(dob[2]), int(dob[3])) if dob else "")


def wiki():
    for suf in ("", " (tennis)", " (tennis player)"):
        todo = [i for i in order if B["wiki"].get(i, {}).get("at", "") < (dt.date.today() - dt.timedelta(60)).isoformat() or suf and B["wiki"][i].get("no") and B["wiki"][i]["at"] == TODAY]
        for k in range(0, len(todo), 40):
            if time.time() > END: return
            L = todo[k:k + 40]; T = {i: P[i]["n"] + suf for i in L}
            r = safe(get, "https://en.wikipedia.org/w/api.php", action="query", prop="revisions", rvprop="content", rvslots="main", rvsection=0, redirects=1, format="json", formatversion=2, titles="|".join(dict.fromkeys(T.values())))
            if not r: continue
            q = r["query"]; mv = {x["from"]: x["to"] for x in q.get("normalized", []) + q.get("redirects", [])}; pg = {x["title"]: x for x in q["pages"]}
            for i in L:
                t = T[i]
                for _ in range(3): t = mv.get(t, t)
                x = pg.get(t) or {}; z = infobox(x["revisions"][0]["slots"]["main"]["content"]) if x.get("revisions") else None
                ok = z and (not z["dob"] or not P[i].get("dob") or z["dob"][:4] == P[i]["dob"][:4]); z = z if ok else {"no": 1}; z.pop("dob", None); B["wiki"][i] = {**z, "at": TODAY}
    print("Wikipedia", sum("no" not in x for x in B["wiki"].values()), "of", len(B["wiki"]))


def known(i, k): return any(B.get(q, {}).get(i, {}).get(k) for q in ("atp", "wim", "wta", "wiki"))


def espn():
    """height for the ranked players nobody above has"""
    E = B.setdefault("espn", {}); n = 0
    for i in [i for i in order if i in RK and not known(i, "ht") and E.get(i, {}).get("at", "") < (dt.date.today() - dt.timedelta(60)).isoformat()][:250]:
        if time.time() > END + 60: break
        q = safe(get, "https://site.web.api.espn.com/apis/common/v3/search", query=P[i]["n"], type="player", sport="tennis", limit=5) or {}; E[i] = {"at": TODAY}; time.sleep(.4)
        for x in q.get("items", []):
            if not set(plain(x.get("displayName", "")).split()) & set(plain(P[i]["n"]).split()[-1:]): continue
            a = safe(get, f"https://sports.core.api.espn.com/v2/sports/tennis/leagues/{'atp' if i[0] == 'a' else 'wta'}/athletes/{x['id']}") or {}; time.sleep(.3)
            if P[i].get("dob") and a.get("dateOfBirth", "")[:4] != P[i]["dob"][:4]: continue
            if a.get("height"): E[i]["ht"] = round(a["height"] * 2.54); n += 1
            if a.get("weight") and i[0] == "a": E[i]["wt"] = round(a["weight"] * .4536)
            break
    print("ESPN", n, "of", len(E))


def abstract():
    """backhand of the ranked men nobody above has (it has none for women), a few each run"""
    A = B.setdefault("ta", {}); n = 0
    for i in [i for i in order if i[0] == "a" and (RK.get(i) or [9999])[0] <= 500 and not known(i, "bh") and A.get(i, {}).get("at", "") < (dt.date.today() - dt.timedelta(60)).isoformat()][:15]:
        if time.time() > END + 60 and len(sys.argv) < 3: break
        nm = "".join(re.findall(r"[A-Za-z]+", unicodedata.normalize("NFD", P[i]["n"]).encode("ascii", "ignore").decode()))
        try: x = text(f"https://www.tennisabstract.com/cgi-bin/player-classic.cgi?p={nm}")
        except urllib.error.HTTPError as e:
            if e.code == 429: print("  Tennis Abstract: enough for now"); break
            continue
        except OSError: continue
        time.sleep(4)
        v = lambda k: (re.search(rf"var {k} ?= ?'?\"?([^;'\"]*)", x) or [0, ""])[1].strip(); ok = v("dob")[:4] == (P[i].get("dob") or "----")[:4]
        A[i] = {"at": TODAY, **({"bh": int(v("backhand"))} if ok and v("backhand") in ("1", "2") else {})}; n += "bh" in A[i]
    print("Tennis Abstract", n, "of", len(A))


if old("wim", 20): safe(wimbledon)
if old("atp", 6): safe(atp)
safe(wiki); safe(wta); safe(espn); safe(abstract); json.dump(B, open(F, "w"), separators=(",", ":"), sort_keys=True)
HA, was, cmp = {}, {}, {}
BH = {x[0]: int(x[1]) for x in (l.split("|") for l in open(os.path.join(ROOT, "scripts", "backhand.txt"), encoding="utf-8") if "|" in l)}      # backhands no source has, given by Panos (30 Dec 2026)
for i, d in P.items():
    z = B.get("atp", {}).get(i, {}); y, u = B.get("espn", {}).get(i, {}), B.get("ta", {}).get(i, {}); a, b, c = B["wim"].get(i, {}), B["wta"].get(i, {}), B["wiki"].get(i, {}); first = lambda k, *L: next((x[k] for x in L if x.get(k)), None)
    for k in ("ht", "wt", "hand", "bh"):
        o, n = d.get(k), first(k, *((z, a, c) if i[0] == "a" else (b, c, a)), y, u)
        if k == "ht" and a.get(k) and a.get(k) == c.get(k) and i[0] == "a": n = a[k]
        if n and o: cmp.setdefault((i[0], k), [0, 0]); cmp[(i[0], k)][0] += 1; cmp[(i[0], k)][1] += o != n
        d[k] = n or (o if k in ("hand", "bh") else None)          # the older height and weight lists are wrong too often (1 in 5 and 1 in 3)
    d["bh"] = d["bh"] or BH.get(i)
    if i[0] == "w": d["wt"] = None                                  # the WTA gives no weights
    HA[i] = d["hand"]
for i, d in P.items():
    for m in d["m"]:
        if m[7] in HA: m[10] = HA[m[7]]
    json.dump(d, open(os.path.join(D, "p", i + ".json"), "w"), separators=(",", ":"), ensure_ascii=False)
f = os.path.join(D, "players.json"); L = json.load(open(f))
for p in L:
    if p[0] in HA: p[5] = HA[p[0]]
json.dump(L, open(f, "w"), separators=(",", ":"), ensure_ascii=False)
print("old values checked and how many were wrong", cmp)
for t in "aw":
    for n in (100, 200, 500): T = [P[i] for i in P if i[0] == t and (RK.get(i) or [9999])[0] <= n]; print(t, "top", n, len(T), {k: sum(bool(p[k]) for p in T) for k in ("ht", "wt", "hand", "bh")}, "missing", [p["n"] for p in T if not (p["ht"] and p["hand"] and p["bh"])][:25] if n < 500 else "")
