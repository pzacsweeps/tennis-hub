# second half of build.py: ratings, court speed, player totals, files
import itertools
os.makedirs(OUT, exist_ok=True)
# the country a player represents, from the official ranking lists (written by rankings.py)
NAT = json.load(open(os.path.join(ROOT, "state", "nations.json"))) if os.path.exists(os.path.join(ROOT, "state", "nations.json")) else {}
for i, c in NAT.items():
    if i in P: P[i]["cc"] = c
for p in P.values(): p["cc"] = {"COR": "KOR", "NMI": "MNP", "POC": ""}.get(p["cc"], p["cc"] or "")
W = lambda p, o: (os.makedirs(os.path.dirname(os.path.join(OUT, p)), exist_ok=True), json.dump(o, open(os.path.join(OUT, p), "w"), separators=(",", ":"), ensure_ascii=False))
# 1. Elo (all matches in time order; surface ratings: hard incl. indoor, clay, grass)
elo, se, cnt, scn = {}, {}, collections.Counter(), collections.Counter()
G3 = {"H": "H", "I": "H", "C": "C", "G": "G"}
for m in M:
    w, l, g = m["w"], m["l"], G3[E[m["e"]]["s"]]; k = 1.1 if E[m["e"]]["lv"] == "GS" else 1.0
    st = 1500 if E[m["e"]]["lv"] not in ("CH", "125") else 1400
    for R, a, b, C in ((elo, w, l, cnt), (se, (w, g), (l, g), scn)):
        x, y = R.get(a, st), R.get(b, st); p = 1 / (1 + 10 ** ((y - x) / 400)); f = .5 if m["ret"] else 1
        R[a] = x + f * k * 250 / (C[a] + 5) ** .4 * (1 - p); R[b] = y - f * k * 250 / (C[b] + 5) ** .4 * (1 - p); C[a] += 1; C[b] += 1
last = {}
for m in M: last[m["w"]] = last[m["l"]] = when(m)
ACT = {i for i, d in last.items() if d >= ACTIVE_FROM}
SEL = lambda i, g: round(.5 * elo.get(i, 1400) + .5 * se.get((i, g), elo.get(i, 1400)))
rankE = {}
for t in "aw":
    pool = [i for i in ACT if i[0] == t and cnt[i] >= 20 and last[i] >= TODAY - dt.timedelta(300)]
    rankE[t] = {i: n + 1 for n, i in enumerate(sorted(pool, key=lambda i: -elo[i]))}
    for g in "HCG": rankE[t + g] = {i: n + 1 for n, i in enumerate(sorted(pool, key=lambda i: -SEL(i, g)))}
print("top", [(P[i]["n"], round(elo[i])) for i in list(rankE["a"])[:6]], [(P[i]["n"], round(elo[i])) for i in list(rankE["w"])[:6]])
# 2. court speed: aces per service point against what these servers and returners normally give, 100 = average court
speed = {}
for t in "aw":
    X = [m for m in M if m["b"] and m["e"][0] == t and E[m["e"]]["y"] >= 2021]
    S, Rr, Ev = collections.defaultdict(lambda: 1.0), collections.defaultdict(lambda: 1.0), collections.defaultdict(lambda: 1.0)
    rows = [(m[s], m[o], m["e"], z[0], z[2]) for m in X for s, o, z in (("w", "l", m["b"][0]), ("l", "w", m["b"][1]))]
    mu = sum(r[3] for r in rows) / sum(r[4] for r in rows)
    for it in range(12):
        for D_, ix, pr in ((S, 0, 6), (Rr, 1, 6), (Ev, 2, 4)):
            a, x = collections.Counter(), collections.Counter()
            for r in rows:
                v = [S[r[0]], Rr[r[1]], Ev[r[2]]]; v[ix] = 1; a[r[ix]] += r[3]; x[r[ix]] += r[4] * mu * v[0] * v[1] * v[2]
            for k in x: D_[k] = (a[k] + pr) / (x[k] + pr)
    n = collections.Counter(m["e"] for m in X)
    for e in n:
        if n[e] >= 15: speed[e] = round(100 * Ev[e])
# aces go up a little every season, so level the seasons first (same surface against same surface); labels come from tour events only
import statistics as st_
for t in "aw":
    kind = lambda e: (E[e]["s"], E[e]["lv"] in ("CH", "125")); K = [e for e in speed if e[0] == t]; G = collections.defaultdict(list); Yr = collections.defaultdict(list)
    for e in K: G[kind(e)].append(speed[e])
    md = {k: st_.median(v) for k, v in G.items()}
    for e in K: Yr[E[e]["y"]].append(speed[e] / md[kind(e)])
    yf = {y: st_.median(v) for y, v in Yr.items()}; mid = st_.mean(speed[e] / yf[E[e]["y"]] for e in K if E[e]["lv"] not in ("CH", "125"))
    for e in K: speed[e] = round(100 * speed[e] / yf[E[e]["y"]] / mid)
    print("season levels", t, {y: round(v, 2) for y, v in sorted(yf.items())})
cut = {t: sorted(v for e, v in speed.items() if e[0] == t and E[e]["lv"] not in ("CH", "125")) for t in "aw"}


def lab(e):
    v = speed.get(e)
    if v is None: return None
    q = bisect.bisect_left(cut[e[0]], v) / len(cut[e[0]]); return ["Very slow", "Slow", "Medium", "Fast", "Very fast"][min(4, int(q * 5))]


# 3. venues
import collections.abc
for n in ("Set", "Iterable", "Mapping", "Sequence"): setattr(collections, n, getattr(collections.abc, n))
from allcities import cities as AC
import pycountry
IOC = {"GER": "DE", "SUI": "CH", "NED": "NL", "POR": "PT", "CRO": "HR", "DEN": "DK", "GRE": "GR", "BUL": "BG", "SLO": "SI", "LAT": "LV", "RSA": "ZA", "CHI": "CL", "PAR": "PY", "URU": "UY", "PHI": "PH", "INA": "ID", "MAS": "MY", "VIE": "VN", "UAE": "AE", "KSA": "SA", "KUW": "KW", "BRN": "BH", "TPE": "TW", "PUR": "PR", "GUA": "GT", "CRC": "CR", "HON": "HN", "ESA": "SV", "BAR": "BB", "BAH": "BS", "ALG": "DZ", "NGR": "NG", "ZIM": "ZW", "MRI": "MU", "IRI": "IR", "NCA": "NC", "MON": "MC", "LIB": "LB", "GUD": "GP", "TOG": "TG", "ANG": "AO", "SEY": "SC", "KOS": "XK"}


def iso2(c):
    if not c: return None
    if c in IOC: return IOC[c]
    x = pycountry.countries.get(alpha_3=c); return x.alpha_2 if x else None


byc = collections.defaultdict(list); nk = lambda s: "".join(norm(re.sub(r"^(st)\.? ", "saint ", s, flags=re.I)))
for c in AC:
    for n in {nk(c.name), nk(c.asciiname)} | {nk(a) for a in (c.alternatenames or []) if a and c.population > 3000}:
        if n: byc[n].append(c)
FIX = {"washington": ("Washington, D.C.", "US"), "washingtondc": ("Washington, D.C.", "US"), "morelos": ("Cuernavaca", "MX"), "hersonissos": ("Heraklion", "GR"), "loscabos": ("Cabo San Lucas", "MX"), "playford": ("Adelaide", "AU"), "nursultan": ("Astana", "KZ"), "grancanaria": ("Las Palmas de Gran Canaria", "ES"), "brazzaville": ("Brazzaville", "CG"), "somabay": ("Hurghada", "EG"), "montemar": ("Alicante", "ES"), "capcana": ("Punta Cana", "DO"), "menorca": ("Ciutadella", "ES"), "heilbronnbadrappenau": ("Heilbronn", "DE"), "costadosauipe": ("Salvador", "BR"), "oeirasindoor": ("Oeiras", "PT"), "oeirasoutdoor": ("Oeiras", "PT"), "salzburganif": ("Salzburg", "AT"), "losinj": ("Mali Lošinj", "HR"), "eckental": ("Nuremberg", "DE"), "montechiarugoloparma": ("Parma", "IT"), "parmamontechiarugolo": ("Parma", "IT"), "ottignieslouvainlaneuve": ("Ottignies", "BE"), "riyadhfinals": ("Riyadh", "SA"), "cancunfinals": ("Cancún", "MX"), "fortworthfinals": ("Fort Worth", "US"), "guadalajarafinals": ("Guadalajara", "MX"), "tokyoolympics": ("Tokyo", "JP"), "parisolympics": ("Paris", "FR"), "roehampton": ("London", "GB"), "guangzhounansha": ("Guangzhou", "CN"), "danderyd": ("Stockholm", "SE"), "palmasdelmar": ("Humacao", "PR"), "yarravalleyclassic": ("Melbourne", "AU"), "gippslandtrophy": ("Melbourne", "AU"), "grampianstrophy": ("Melbourne", "AU"), "phillipislandtrophy": ("Melbourne", "AU"), "dubaiausopenqualies": ("Dubai", "AE"), "lasfranquesasdelvalles": ("Granollers", "ES"), "birmingham": ("Birmingham", "GB"), "belgrade": ("Belgrade", "RS"), "charleston": ("Charleston", "US"), "wimbledon": ("London", "GB"), "rolandgarros": ("Paris", "FR"), "usopen": ("New York City", "US"), "australianopen": ("Melbourne", "AU"), "canadamasters": ("Toronto", "CA"), "canadianopen": ("Toronto", "CA"), "newport": ("Newport", "US"), "queensclub": ("London", "GB"), "perthsydney": ("Sydney", "AU"), "newyork": ("New York City", "US"), "sanjose": ("San Jose", "US"), "hawaii": ("Honolulu", "US"), "majorca": ("Palma", "ES"), "mallorca": ("Palma", "ES"), "hertogenbosch": ("'s-Hertogenbosch", "NL"), "shertogenbosch": ("'s-Hertogenbosch", "NL"), "ilkley": ("Ilkley", "GB"), "cincinnati": ("Cincinnati", "US"), "oeiras": ("Oeiras", "PT"), "bucharest": ("Bucharest", "RO"), "kitzbuhel": ("Kitzbühel", "AT"), "estoril": ("Estoril", "PT"), "gstaad": ("Gstaad", "CH")}
miss = collections.Counter()


# the country where the feed gives only a town that has a bigger namesake, or no town at all
C2X = {"valencia": "ES", "santacruz": "BO", "bali": "ID", "bol": "HR", "grado": "IT", "biel": "CH", "antwerp": "BE", "hanover": "DE", "andorra": "AD", "tenerife": "ES", "mauthausen": "AT", "danubeupperaustriaopen": "AT", "kozerki": "PL", "szekesfehevar": "HU", "kachreti": "GE",
       "unitedcup": "AU", "ameliaisland": "US", "belgianopen": "BE", "hopeisland": "AU", "japanopen": "JP", "japanopentokyo": "JP", "kremlincup": "RU", "portschach": "AT", "warrnambool": "AU", "victoria": "AU"}


def place(city, cc):
    city = re.sub(r"( 125K?)?( \d)?$", "", city); k = nk(city); c2 = iso2(cc) or C2X.get(k)
    if k in FIX: k, c2 = nk(FIX[k][0]), FIX[k][1]
    L = [c for c in byc.get(k, []) if not c2 or c.country_code == c2]
    L = [c for c in L if k in (nk(c.name), nk(c.asciiname))] or L          # the real name before a nickname
    if not L: miss[(city, cc)] += 1; return None
    st = {"midland": "MI", "concord": "MA"}.get(k)
    if st: L = [c for c in L if c.admin1_code == st] or L
    c = max(L, key=lambda c: c.population); return dict(alt=c.elevation or c.dem, nm=c.name, tz=c.timezone, c2=c.country_code, lat=round(c.latitude, 2), lon=round(c.longitude, 2))


VEN = {}
for e in E.values():
    k = (e["city"], e["cc"])
    if e["y"] >= EVENTS_FROM and k not in VEN: VEN[k] = place(*k)
print("venues", len(VEN), "without altitude", len(miss), list(miss) if os.environ.get("MISS") else "")
PLC = {}


def land(e):
    """ISO code of the country an event is played in"""
    k = (e["city"], e["cc"])
    if k not in PLC: v = VEN.get(k) or (place(*k) if " vs " not in e["city"] and "BJK" not in e["city"] else None); PLC[k] = ("HK" if "hongkong" in nk(e["city"]) else None) or iso2(e["cc"]) or (v or {}).get("c2") or C2X.get(nk(re.sub(r"( 125K?)?( \d)?$", "", e["city"])))
    return PLC[k]


for e in E.values(): e["c2"] = land(e)
# 4. totals per player: one list of counts per period and surface
F = "W L sw sl gw gl tw tl dw dl mn nm n ace df sp in1 w1 w2 sg bs bf oace odf rp ri rw1 rw2 rg bc bo f1w f1l cb f0 st s0 RW RL LW LL FW FL UW UL pr prn gt gn".split(); FI = {k: i for i, k in enumerate(F)}
Y0, L0 = dt.date(TODAY.year if TODAY.month > 1 else TODAY.year, 1, 1), TODAY - dt.timedelta(364)
T = collections.defaultdict(lambda: [0] * len(F)); PM = collections.defaultdict(list)
for m in M:
    e, day = E[m["e"]], when(m); m["day"] = day
    per = ["C"] + (["L"] if day >= L0 else []) + (["Y"] if e["y"] == TODAY.year else [])
    for me, op, won in ((m["w"], m["l"], 1), (m["l"], m["w"], 0)):
        if me not in ACT: continue
        PM[me].append((m, won))
        if e["lv"] == "NextGen" and False: continue
        sc = m["sc"] if won else [(b, a, t) for a, b, t in m["sc"]]; x = dict.fromkeys(F, 0); full = not m["ret"] and not m.get("inc")
        x["W" if won else "L"] = 1
        done = [(a, b) for a, b, _ in sc if max(a, b) >= 6 and abs(a - b) >= 1] if not full else [(a, b) for a, b, _ in sc]
        x["sw"] = sum(a > b for a, b in done); x["sl"] = sum(a < b for a, b in done); x["gw"] = 0 if m.get("inc") else sum(a for a, b, _ in sc if a < 30); x["gl"] = 0 if m.get("inc") else sum(b for a, b, _ in sc if b < 30)
        if m.get("inc"): x["pr"] = 0
        x["tw"] = sum(a == 7 and b == 6 for a, b in done); x["tl"] = sum(a == 6 and b == 7 for a, b in done)
        if full:
            need = 3 if max(x["sw"], x["sl"]) == 3 else 2
            if x["sw"] + x["sl"] == 2 * need - 1: x["dw" if won else "dl"] = 1
            x["gt"] = x["gw"] + x["gl"]; x["gn"] = 1
            if done:
                f = done[0][0] > done[0][1]
                if f: x["f1w" if won else "f1l"] = 1
                else: x["cb"] = won; x["f0"] = 1
            if won and x["sl"] == 0: x["st"] = 1
            if not won and x["sw"] == 0: x["s0"] = 1
            if m["mn"]: x["mn"] = m["mn"]; x["nm"] = 1
        h = P[op]["hand"]
        if h in ("R", "L"): x[h + ("W" if won else "L")] = 1
        o = m["o"]
        if o and o[2] and o[3]:
            a, b = (o[2], o[3]) if won else (o[3], o[2])
            if a != b: x[("F" if a < b else "U") + ("W" if won else "L")] = 1
            if not m["ret"]: x["pr"] = round(a - 1 if won else -1, 3); x["prn"] = 1
        if m["b"]:
            z, q = m["b"] if won else m["b"][::-1]; x["n"] = 1
            for k, v in zip(("ace", "df", "sp", "in1", "w1", "w2", "sg", "bs", "bf"), z): x[k] = v
            x["oace"], x["odf"], x["rp"], x["ri"], x["rg"] = q[0], q[1], q[2], q[3], q[6]; x["rw1"] = q[3] - q[4]; x["rw2"] = q[2] - q[3] - q[5]; x["bo"] = q[8]; x["bc"] = q[8] - q[7]
        v = [x[k] for k in F]
        for p in per:
            for s in ("A", e["s"]):
                t = T[(me, p, s)]
                for i, y in enumerate(v):
                    if y: t[i] += y
# 5. write
for d in ("p", "e"):
    for f in glob.glob(os.path.join(OUT, d, "*.json")): os.remove(f)
use = {i for i in ACT if len(PM[i]) >= 5}
SC = lambda sc: "W/O" if not sc else " ".join(f"{a}-{b}" + (f"({t})" if t is not None else "") for a, b, t in sc)
for e in E.values(): e["n"] = re.sub(r"\s+(presented|présenté|powered)\s.*|\s+20\d\d$|^20\d\d\s+", "", e["n"], flags=re.I)
for e in E.values(): e["n"] = re.sub(r"\bDe\b", "de", e["n"].title()) if e["n"].isupper() and len(e["n"]) > 9 else e["n"]
for e in E.values(): e["n"] = re.sub(r"\bUs\b", "US", e["n"])
evs = {k: e for k, e in E.items() if e["y"] >= EVENTS_FROM and not e["n"].startswith("BJK Cup")}
# the later WTA feed leaves walkovers out: add one where a round has exactly one player who moved on without a match and one who vanished
KO = ["R128", "R64", "R32", "R16", "QF", "SF", "F"]; added = 0
for k in evs:
    if k[0] != "w": continue
    L = byev[k]; have = [r for r in KO if any(m["r"] == r for m in L)]
    for _ in range(4):
        ch = 0
        for i in range(1, len(KO)):
            r = KO[i]
            if r not in have or KO[i - 1] not in have: continue
            cur = {x for m in L if m["r"] == r for x in (m["w"], m["l"])}; prev_ = {m["w"] for m in L if m["r"] == KO[i - 1]}
            nxt = {x for m in L if i + 1 < len(KO) and m["r"] == KO[i + 1] for x in (m["w"], m["l"])}
            up = nxt - cur; gone = prev_ - cur - up
            full = sum(m["r"] == r for m in L) < 2 ** (len(KO) - 1 - i)
            if len(up) == 1 and len(gone) == 1 and full:
                L.append(dict(e=k, r=r, w=up.pop(), l=gone.pop(), sc=[], ret=False, wo=1, mn=None, b=None, sw="", sl="", d=None, o=None, day=E[k]["a"])); ch = 1; added += 1
        if not ch: break
print("walkovers inferred", added)
mid = {}
for k in evs:
    for i, m in enumerate(byev[k]): mid[id(m)] = i
R3 = lambda v: None if v is None else round(v, 2)
WOP = collections.defaultdict(list)                                # matches given up before the start
for k, L in byev.items():
    for m in L:
        if m.get("wo") and k in E and m["l"] in use: WOP[m["l"]].append([E[k]["a"].isoformat(), k if k in evs else None, E[k]["n"], E[k]["s"], E[k]["lv"], m["r"], m["w"] if m["w"] in use else None, P[m["w"]]["n"], P[m["w"]]["cc"], E[k]["c2"]])
for v in WOP.values(): v.sort(key=lambda z: z[0], reverse=True)
seen_h = collections.Counter()                                     # meetings before each match
for m in M: a, b = (m["w"], m["l"]); m["h2h"] = [seen_h[(a, b)], seen_h[(b, a)]]; seen_h[(a, b)] += 1
for i in use:
    p = P[i]; age = None
    if D(p["dob"]): b = D(p["dob"]); age = TODAY.year - b.year - ((TODAY.month, TODAY.day) < (b.month, b.day))
    ms = []
    for m, won in reversed(PM[i]):
        e = E[m["e"]]; op = m["l"] if won else m["w"]; o = m["o"] or [None] * 4
        ms.append([m["day"].isoformat() if m["d"] else m["day"].isoformat()[:7], m["e"] if m["e"] in evs else None, mid.get(id(m)), e["n"], e["s"], e["lv"], m["r"], op if op in use else None, P[op]["n"], P[op]["cc"], P[op]["hand"], won, SC(m["sc"] if won else [(b, a, t) for a, b, t in m["sc"]]) + (" ret." if m["ret"] else "…" if m.get("inc") else ""),
            R3(o[0] if won else o[1]), R3(o[1] if won else o[0]), R3(o[2] if won else o[3]), R3(o[3] if won else o[2]), [*(m["b"][0 if won else 1][:9]), *(m["b"][1 if won else 0][:9])] if m["b"] else 0, e["ser"], m["mn"], 1 if m["r"][0] == "Q" and m["r"] != "QF" else 0, e["c2"], *([] if m["d"] else [e["a"].isoformat() + "|" + e["b"].isoformat()])])
    t = i[0]
    W(f"p/{i}.json", dict(id=i, n=p["n"], cc=p["cc"], age=age, dob=p["dob"], hand=p["hand"], bh=p["bh"], ht=p["ht"], wt=p["wt"], pro=p["pro"], birth=p["birth"], res=p["res"],
        elo=[round(elo[i]), rankE[t].get(i), *itertools.chain(*[(SEL(i, g), rankE[t + g].get(i)) for g in "HCG"])], titles=sum(1 for m, w in PM[i] if w and m["r"] == "F" and E[m["e"]]["lv"] != "Team"), wo=WOP.get(i, []), m=ms))
series = collections.defaultdict(list)
for k, e in E.items(): series[e["ser"]].append(k)
RN = ["Q1", "Q2", "Q3", "RR", "R128", "R64", "R32", "R16", "QF", "SF", "BR", "F"]


def draw(L, rounds, roots):
    """order each round so winners sit next to the match they came from; the last round comes first in the recursion"""
    by = {r: [m for m in L if m["r"] == r] for r in rounds}; by = {r: v for r, v in by.items() if v}; rs = [r for r in rounds if r in by]
    if not rs: return []
    cur = sorted(by[rs[-1]], key=lambda m: mid[id(m)]); out = [[mid[id(m)] for m in cur]]
    for r in reversed(rs[:-1]):
        f = {m["w"]: m for m in by[r]}; nx = []
        for m in cur:
            for s in (("w", "l") if m is None or not m.get("flip") else ("l", "w")): nx.append(f.pop(m[s], None) if m else None)
        cur = nx + list(f.values()); out.append([mid[id(m)] if m else None for m in cur])
    return [[r, o] for r, o in zip(rs, reversed(out))]


for k, e in evs.items():
    L = byev[k]; past = []
    for x in sorted(series[e["ser"]], key=lambda x: -E[x]["y"]):
        f = [m for m in byev[x] if m["r"] == "F"]
        if f and E[x]["lv"] != "Team": m = f[-1]; past.append([E[x]["y"], m["w"] if m["w"] in use else None, P[m["w"]]["n"], P[m["w"]]["cc"], m["l"] if m["l"] in use else None, P[m["l"]]["n"], P[m["l"]]["cc"], SC(m["sc"]) + (" ret." if m["ret"] else "…" if m.get("inc") else ""), E[x]["s"], x if x in evs else None])
    hist = []
    for x in sorted(series[e["ser"]], key=lambda x: -E[x]["y"])[:8]:
        B = [m for m in byev[x] if m["b"]]; C = [m for m in byev[x] if not m["ret"] and m["sc"] and not m.get("inc")]; O = [m for m in byev[x] if m["o"] and m["o"][2] and m["o"][3] and m["o"][2] != m["o"][3]]
        if len(C) < 10: continue
        sg = sum(z[6] for m in B for z in m["b"]); br = sum(z[8] - z[7] for m in B for z in m["b"]); sp = sum(z[2] for m in B for z in m["b"])
        b5 = E[x]["lv"] == "GS" and x[0] == "a"
        hist.append([E[x]["y"], speed.get(x), lab(x), round(sum(z[0] for m in B for z in m["b"]) / sp * 100, 1) if sp else None, round((1 - br / sg) * 100, 1) if sg else None, round(sum(a + b for m in C for a, b, _ in m["sc"] if a < 30) / len(C), 1),
            round(100 * sum(any({a, b} == {6, 7} for a, b, _ in m["sc"]) for m in C) / len(C)), round(100 * sum(len(m["sc"]) >= 3 if not b5 else len(m["sc"]) == 5 for m in C) / len(C)), round(100 * sum(m["o"][2] < m["o"][3] for m in O) / len(O)) if len(O) >= 10 else None])
    v = VEN.get((e["city"], e["cc"])) or {}
    if nk(re.sub(r"( 125K?)?( \d)?$", "", e["city"])) in FIX and v: e["city"] = v["nm"]
    pl = {}
    for m in L:
        for s, z in ((m["w"], m["sw"]), (m["l"], m["sl"])): 
            q = P[s]; pl.setdefault(s, [q["n"], q["cc"], z or None, 1 if s in use else 0]); pl[s][2] = pl[s][2] or z or None
    ms = [[m["w"], m["l"], m["r"], SC(m["sc"]) + (" ret." if m["ret"] else "…" if m.get("inc") else ""), m["d"].date().isoformat() if m["d"] else None, m["mn"], m["b"], [R3(x) for x in m["o"]] if m["o"] else None, m.get("h2h")] for m in L]
    q = draw(L, ["Q1", "Q2", "Q3"], None); mainr = [r for r in ("R128", "R64", "R32", "R16", "QF", "SF", "F")]
    n1 = sum(m["r"] in mainr for m in L); e["dr"] = e["dr"] or max([n1 + 1] + [E[x]["dr"] for x in series[e["ser"]] if E[x]["y"] == e["y"] - 1 and E[x]["lv"] == e["lv"] and E[x]["dr"] < 129])
    e["v"] = v; e["city"] = re.sub(r" 125K?( \d)?$", "", e["city"]); W(f"e/{k}.json", dict(id=k, t=e["t"], n=e["n"], y=e["y"], ser=e["ser"], city=e["city"], cc=e["cc"], c2=e["c2"], alt=v.get("alt"), tz=v.get("tz"), s=e["s"], lv=e["lv"], a=e["a"].isoformat(), b=e["b"].isoformat(), dr=e["dr"], pm=e["pm"], cur=e["cur"], sp=speed.get(k), spl=lab(k),
        pl=pl, m=ms, md=draw(L, mainr, None), qd=q, rr=[mid[id(m)] for m in L if m["r"] in ("RR", "BR")], past=past, hist=hist))
json.dump([[k, e["n"], e["t"], e["y"], e["lv"], e["s"], e["a"].isoformat(), e["b"].isoformat(), e["city"], e["c2"]] for k, e in E.items() if e["y"] >= 2012], open(os.path.join(ROOT, "evall.json"), "w"), ensure_ascii=False)       # for doubles.py
W("events.json", [[k, e["n"], e["t"], e["y"], e["lv"], e["s"], e["a"].isoformat(), e["b"].isoformat(), e["city"], e["c2"], e["v"].get("alt"), speed.get(k), lab(k), e["dr"], next((P[m["w"]]["n"] for m in byev[k] if m["r"] == "F"), None), next((m["w"] for m in byev[k] if m["r"] == "F" and m["w"] in use), None)] for k, e in sorted(evs.items(), key=lambda x: (x[1]["a"], x[0]))])
W("players.json", [[i, P[i]["n"], P[i]["cc"], rankE[i[0]].get(i), round(elo[i]), P[i]["hand"], TODAY.year - int(P[i]["dob"][:4]) if P[i]["dob"] else None, sum(T[(i, "Y", "A")][:1]) if (i, "Y", "A") in T else 0, T[(i, "Y", "A")][1] if (i, "Y", "A") in T else 0] for i in sorted(use, key=lambda i: (rankE[i[0]].get(i) or 9999, -elo[i]))])
days = collections.defaultdict(list)
for k, e in evs.items():
    if e["b"] >= TODAY - dt.timedelta(370):
        for i, m in enumerate(byev[k]):
            if m["d"]: days[m["d"].date().isoformat()].append([k, i, m["d"].strftime("%H:%M"), m["r"], m["w"], P[m["w"]]["n"], P[m["w"]]["cc"], m["l"], P[m["l"]]["n"], P[m["l"]]["cc"], SC(m["sc"]) + (" ret." if m["ret"] else "…" if m.get("inc") else ""), [R3(x) for x in m["o"]] if m["o"] else None, m.get("h2h")])
W("days.json", dict(days=sorted(days), last=max(days)))
for d in glob.glob(os.path.join(OUT, "d", "*.json")): os.remove(d)
for d, L in days.items(): W(f"d/{d}.json", L)
# next events, from the public calendar file (names, dates, places only)
W("meta.json", dict(built=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), today=TODAY.isoformat(), F=F, wtaBox=D(WTA_END).isoformat(), players=len(use), events=len(evs)))
print("players", len(use), "events", len(evs), "size MB", round(sum(os.path.getsize(f) for f in glob.glob(OUT + "/**/*.json", recursive=True)) / 1e6, 1))
O = [m for m in M if m["o"] and m["o"][2] and m["o"][3]]
for t in "aw": X = [m for m in O if m["e"][0] == t and m["o"][2] != m["o"][3]]; print(t, "with odds", len(X), "favourite wins", round(sum(m["o"][2] < m["o"][3] for m in X) / len(X), 3), "margin", round(sum(1 / m["o"][2] + 1 / m["o"][3] for m in X) / len(X), 3))
print("speed", [(E[e]["n"], E[e]["y"], speed[e]) for e in sorted(speed, key=lambda e: -speed[e]) if E[e]["y"] == 2026 and E[e]["lv"] in ("GS", "1000")])
