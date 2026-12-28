"""Weekly official rankings -> data/r/index.json, data/r/{list}-{date}.json rows [rank,id,name,country,points], and data/rk.json (latest rank of every player).
python3 scripts/rankings.py <tennis-history-data> <courtside-rankings> <predyktor>"""
import collections, csv, glob, json, os, re, sys, unicodedata
H, C, X = sys.argv[1:4]; OUT = "data/r"; os.makedirs(OUT, exist_ok=True); FROM = "2026-01-01"
nk = lambda s: " ".join(sorted(re.sub(r"[^a-z ]", "", unicodedata.normalize("NFD", (s or "").replace("ł", "l").replace("ø", "o").replace("đ", "d").replace("-", " ")).encode("ascii", "ignore").decode().lower()).split()))
nk1 = lambda s: re.sub(r"[^a-z ]", "", unicodedata.normalize("NFD", (s or "").replace("ł", "l").replace("ø", "o").replace("đ", "d").replace("-", " ")).encode("ascii", "ignore").decode().lower()).strip()
PL = json.load(open("data/players.json")); ids = collections.defaultdict(list); info = {}
for p in json.load(open("data/players.json")): ids[(p[0][0], nk(p[1]))].append(p); info[p[0]] = p


def pid(t, name, cc=None, sid=None):
    if t == "w" and sid and "w" + sid in info: return "w" + sid
    c = ids.get((t, nk(name))) or []
    if len(c) > 1: c = [p for p in c if p[2] == cc] or c
    if not c:
        w = set(nk(name).split()); c = [p for (g, k), v in ids.items() if g == t and len(w) > 1 and (w <= set(k.split()) or (len(k.split()) > 1 and set(k.split()) <= w)) for p in v if not cc or p[2] == cc]
    if len(c) != 1:                                                # "Aleksandr" for "Alexander", "Xin Yu" for "Xinyu"
        w = nk1(name); c = [p for p in PL if p[0][0] == t and (nk1(p[1]).replace(" ", "") in (w.replace(" ", ""), "".join(w.split()[1:] + w.split()[:1])) or (nk1(p[1]).split()[-1:] == w.split()[-1:] and nk1(p[1])[:2] == w[:2] and len(w.split()) == len(nk1(p[1]).split())))]
    return c[0][0] if len(c) == 1 else None


L = collections.defaultdict(dict)                                  # list -> date -> rows
for t, g in (("a", "atp"), ("w", "wta")):
    R = f"{H}/data/raw/sackmann-archive/{g}/{g}"; ros = {r["player_id"]: r for r in csv.DictReader(open(R + "_players.csv"))}; memo = {}
    fs = glob.glob(R + "_rankings_20s.csv") + [R + "_rankings_current.csv"]
    for f in fs:
        for r in csv.reader(open(f)):
            if not r[0].isdigit(): continue
            d = f"{r[0][:4]}-{r[0][4:6]}-{r[0][6:]}"
            if d < FROM: continue
            q = ros.get(r[2]) or {}; n = f'{q.get("name_first", "")} {q.get("name_last", "")}'.strip()
            if r[2] not in memo: memo[r[2]] = pid(t, n, q.get("ioc"), r[2])
            L[g][d] = L[g].get(d) or {}; L[g][d][r[2]] = [int(r[1]), memo[r[2]], n, q.get("ioc"), int(float(r[3])) if r[3] else None]
    for f in glob.glob(f"{C}/rankings/{g}/*.json"):                # top 100, weeks after June
        d = os.path.basename(f)[:-5]
        if d >= FROM and d not in L[g]:
            for r in json.load(open(f))["items"]: L[g].setdefault(d, {})[r["name"]] = [r["rank"], pid(t, r["name"], r["country"], r["playerId"].split("-")[1]), r["name"], r["country"], r["points"]]
    for f in glob.glob(f"{X}/data/rankings/{g}/2*.json"):          # complete lists of the last weeks
        d = os.path.basename(f)[:-5]
        L[g][d] = {str(i): [r["rank"], pid(t, r["name"], r["country_code"]), r["name"], r["country_code"], r["points"]] for i, r in enumerate(json.load(open(f))["players"])}
for f in glob.glob("scripts/doubles/*.txt"):                       # doubles lists kept by hand or by live.py: rank|name|country|points
    g, d = os.path.basename(f)[:-4].split("_"); t = g[0]
    L[g][d] = {i: [int(a[0]), pid(t, a[1], a[2]), a[1], a[2], int(a[3])] for i, a in enumerate(x.split("|") for x in open(f, encoding="utf-8").read().split("\n") if x)}
for f in glob.glob(OUT + "/*.json"): os.remove(f)
W = lambda p, x: json.dump(x, open(p, "w"), separators=(",", ":"), ensure_ascii=False)
ix = {}; rk = {}
for g, D in L.items():
    ix[g] = [[d, len(D[d])] for d in sorted(D, reverse=True)]
    for d, rows in D.items(): W(f"{OUT}/{g}-{d}.json", sorted(rows.values(), key=lambda r: (r[0], r[2])))
    if g in ("atp", "wta"):
        full = [d for d in sorted(D) if len(D[d]) > 500]
        for d in [full[-1]] + [d for d in sorted(D) if d > full[-1]]:
            for r in D[d].values():
                if r[1]: rk[r[1]] = [r[0], r[4], d]
        un = [r[2] for r in D[full[-1]].values() if not r[1]][:8]; print(g, "weeks", len(D), "latest full", full[-1], len(D[full[-1]]), "linked", sum(1 for r in D[full[-1]].values() if r[1]), "first without a page", un)
W(OUT + "/index.json", ix); W("data/rk.json", rk)
