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
        w = set(nk(name).split()); c = [p for (g, k), v in ids.items() if g == t and len(w) > 1 and (w <= set(k.split()) or (len(k.split()) > 1 and set(k.split()) <= w)) for p in v if not cc or p[2] in (cc, "")]
    if len(c) != 1:                                                # "Aleksandr" for "Alexander", "Xin Yu" for "Xinyu"
        w = nk1(name); c = [p for p in PL if p[0][0] == t and (nk1(p[1]).replace(" ", "") in (w.replace(" ", ""), "".join(w.split()[1:] + w.split()[:1])) or (nk1(p[1]).split()[-1:] == w.split()[-1:] and nk1(p[1])[:2] == w[:2] and len(w.split()) == len(nk1(p[1]).split())))]
    if len(c) > 1:                                                 # the same letters ("Xin Yu Wang") before a similar name ("Xiyu Wang")
        w = nk1(name).replace(" ", ""); c = [p for p in c if nk1(p[1]).replace(" ", "") == w] or c
    if len(c) > 1:                                                 # two of the same name: the one who is playing now, when the other is far behind
        q = sorted(c, key=lambda p: p[3] or 9999); c = q[:1] if (q[1][3] or 9999) > 3 * (q[0][3] or 9999) else c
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
for f in glob.glob("scripts/doubles/*.txt") + glob.glob("state/doubles/*.txt"):                       # doubles lists kept by hand or by live.py: rank|name|country|points
    g, d = os.path.basename(f)[:-4].split("_"); t = g[0]
    L[g][d] = {i: [int(a[0]), pid(t, a[1], a[2]), a[1], a[2], int(a[3])] for i, a in enumerate(x.split("|") for x in open(f, encoding="utf-8").read().split("\n") if x)}
# the country every player represents: the newest official list that has him. The lists leave Russians and Belarusians blank, their own country comes from the rosters
NAT = {}; RO = collections.defaultdict(set)
for t, g in (("a", "atp"), ("w", "wta")):
    for r in csv.DictReader(open(f"{H}/data/raw/sackmann-archive/{g}/{g}_players.csv")): RO[(t, nk(r["name_first"] + " " + r["name_last"]))].add(r["ioc"])
EAST = {"Ilia Simakin": "RUS", "Marat Sharipov": "RUS", "Pavel Lagutin": "RUS", "Semen Pankin": "RUS", "Daria Egorova": "RUS", "Darya Khamutsianskaya": "BLR"}
def east(t, i, n):
    c = {info[i][2]} if i in info and info[i][2] in ("RUS", "BLR") else RO.get((t, nk(n)), set()) & {"RUS", "BLR"}
    return EAST.get(n) or (c.pop() if len(c) == 1 else "")
FULL = {g: {d for d in L[g] if len(L[g][d]) > 500 and os.path.exists(f"{X}/data/rankings/{g}/{d}.json")} for g in ("atp", "wta")}
for g in ("atp", "wta", "atpd", "wtad"):
    for d in sorted(L[g], reverse=True):
        for r in L[g][d].values():
            r[3] = {"COR": "KOR", "NMI": "MNP", "POC": ""}.get(r[3], r[3])
            if not r[3]: r[3] = east(g[0], r[1], r[2])
            if r[1] and r[3] and r[1] not in NAT and (d in FULL.get(g, ()) or not info[r[1]][2]): NAT[r[1]] = r[3]
OLD = json.load(open("state/nations.json")) if os.path.exists("state/nations.json") else {}
NAT = {**OLD, **NAT}
for p in PL:                                                       # not on any list: the roster, when the name is unique there
    if p[0] not in NAT and not p[2]:
        c = RO.get((p[0][0], nk(p[1])), set()) - {"", "UNK"}
        if len(c) == 1: NAT[p[0]] = c.pop()
for D_ in L.values():
    for rows in D_.values():
        for r in rows.values():
            if r[1] in NAT: r[3] = NAT[r[1]]
os.makedirs("state", exist_ok=True); json.dump(dict(sorted(NAT.items())), open("state/nations.json", "w"), indent=0)
print("nations", len(NAT), "changed", sum(1 for i, c in NAT.items() if i in info and info[i][2] and info[i][2] != c), "no country in the newest lists", [r[2] for g in FULL for r in L[g][max(L[g])].values() if not r[3]][:40])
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
W("data/rkd.json", {r[1]: [r[0], r[4], max(L[g])] for g in ("atpd", "wtad") for r in L[g][max(L[g])].values() if r[1]})
