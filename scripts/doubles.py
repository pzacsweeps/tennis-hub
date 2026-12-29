"""Doubles of the ATP and WTA since 2012, after build.py: results from ESPN (state/dbl), statistics of the women's matches from the WTA (state/wta).
Writes data/dp/<player>.json (his matches), data/dt/<event>.json (an event), data/dd/<day>.json (a day), and adds the doubles specialists to data/players.json and data/p/.
python3 scripts/doubles.py <ManTennisData folder>"""
import collections, csv, datetime as dt, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from live import ROOT, D, ST, plain
MT = sys.argv[1]; TH = sys.argv[2]; J = lambda p: json.load(open(os.path.join(D, p))); META = J("meta.json"); TODAY = dt.date.fromisoformat(META["today"])
def W(p, x): json.dump(x, open(os.path.join(D, p), "w"), separators=(",", ":"), ensure_ascii=False)
for q in ("dp", "dt", "dd"):
    os.makedirs(os.path.join(D, q), exist_ok=True)
    for f in glob.glob(os.path.join(D, q, "*.json")): os.remove(f)

# ---------- who is who ----------
PL = [p for p in J("players.json") if p[4] is not None]; full, short = collections.defaultdict(list), collections.defaultdict(list)
def keys(t, n):
    w = plain(n).split() or ["x"]; return (t, " ".join(sorted(w))), {(t, w[0][0] + w[-1]), (t, w[-1][0] + w[0])}
for p in PL:
    a, b = keys(p[0][0], p[1]); full[a].append(p)
    for k in b: short[k].append(p)
memo = {}; NEW = {}
def pid(t, n, cc):
    """our id; a doubles specialist gets one of his own"""
    if (t, n) in memo: return memo[(t, n)]
    a, b = keys(t, n); L = full.get(a) or []; w = set(plain(n).split())
    if len(L) != 1: L = [p for p in {x[0]: x for k in b for x in short.get(k, [])}.values() if w <= set(plain(p[1]).split()) or set(plain(p[1]).split()) <= w or p[2] == cc and w & set(plain(p[1]).split())]
    i = L[0][0] if len(L) == 1 else f"{t}d-" + re.sub(r"[^a-z]+", "-", plain(n)).strip("-")
    if len(L) != 1: NEW.setdefault(i, [n, cc, 0, ""])
    memo[(t, n)] = i; return i

# ---------- events ----------
EV = [e for e in json.load(open(os.path.join(ROOT, "evall.json")))]; byy = collections.defaultdict(list); pages = {e[0] for e in J("events.json")}
for e in EV: byy[(e[2], e[3])].append(e)
d_ = dt.date.fromisoformat; GEN = {"open", "international", "tennis", "the", "de", "championships", "championship", "by", "presented", "cup", "masters", "atp", "wta", "men", "women", "s", "ladies", "125", "of", "classic", "tournament"}
tok = lambda s: set(plain(re.sub(r"['’.,/()-]", " ", s)).split()) - GEN
def event(t, y, name, city, a, b):
    """our event of the same tour with matches on these days, by city, then by name"""
    city = re.sub(r"\s*-\s*", "-", city); C = [e for z in (y, y + 1) for e in byy[(t, z)] if d_(e[6]) - dt.timedelta(2) <= a and b <= d_(e[7]) + dt.timedelta(4) and (a - d_(e[6])).days <= (16 if e[4] in ("GS", "1000") else 9) and e[4] not in ("CH", "Team")]; c, n = plain(city.split(",")[0]), tok(name)
    if re.search("banque nationale|national bank|rogers cup", plain(name)):
        L = [e for e in C if e[8] in ("Montreal", "Toronto")]
        if L: return L[0]
    for f in (lambda e: c and c == plain(e[8]), lambda e: c and (c in plain(e[8] + " " + e[1]) or plain(e[8]) and plain(e[8]) in c), lambda e: plain(e[8]) and plain(e[8]) in plain(city), lambda e: n & tok(e[1] + " " + e[8]), lambda e: len(C) == 1 and (a - d_(e[6])).days <= 9):
        L = [e for e in C if f(e)]
        if L: return min(L, key=lambda e: (abs((d_(e[6]) - a).days), e[4] == "125"))
ESP = collections.defaultdict(list)
for f in sorted(glob.glob(os.path.join(ST, "dbl", "*.json"))):
    y = int(f[-9:-5])
    for r in json.load(open(f)).values(): h = r[5]; ESP[(r[3], y, r[0])].append((dt.datetime(y, int(h[:2]), int(h[2:4]), int(h[4:])), r))
def rounds(L):
    """events where ESPN names no rounds: from the last match backwards"""
    L.sort(key=lambda z: z[0]); nx = {}; dep = {}; n = collections.Counter()
    for i in range(len(L) - 1, -1, -1):
        w, l = frozenset(L[i][1][6]), frozenset(L[i][1][8]); dep[i] = dep[nx[w]] + 1 if w in nx else 0; nx[w] = nx[l] = i; n[dep[i]] += 1
    good = n[0] == 1
    for i, z in enumerate(L): k = dep[i]; z[1][4] = ("Q" if n[k] < 2 ** (k - 1) else ["Final", "Semifinal", "Quarterfinal", "R16", "R32", "R64", "R128"][min(k, 6)]) if good else "R"
RD = {"Gold Medal Match": "F", "Bronze Medal Match": "BR", "Final": "F", "Semifinal": "SF", "Quarterfinal": "QF", "Group Stage": "RR", "Round Robin": "RR"}; ST0 = ["R16", "R32", "R64", "R128"]
M, lost, seen = [], [], {}
def day(L):
    """UTC -> the day at the tournament (as in build.py)"""
    h = [x.hour for x in L]; n = lambda *r: sum(x in r for x in h); west = n(19, 20, 21, 22, 23) > n(5, 6, 7, 8, 9, 10); east = not west and n(0, 1, 2, 3, 4) > .2 * len(h)
    return lambda x: x.date() + dt.timedelta(-1 if west and x.hour <= 7 else 1 if east and x.hour >= 21 else 0)
four = lambda n: frozenset((plain(x).split() or ["?"])[-1] for x in n)
for (t, y, _), L in ESP.items():
    if t == "a" and y <= 2019 or t == "w" and y < 2017: continue                             # Jeff Sackmann's archive has these seasons complete
    KNOWN = any(r[4] for _, r in L); L = [z for z in L if z[1][4] or not KNOWN]                       # qualifying comes without a round
    if not KNOWN: rounds(L)
    L = [z for z in L if z[1][4] != "Q"]
    g = day([x for x, _ in L]); a, b = min(g(x) for x, _ in L), max(g(x) for x, _ in L); r0 = L[0][1]; e = event(t, y, r0[1], r0[2], a, b); top = max([int(re.search(r"\d", r[4])[0]) for _, r in L if re.match(r"Round \d", r[4])], default=0)
    if not e: lost.append((t, y, r0[1], r0[2], len(L)))
    for x, r in L:
        q = re.match(r"Round (\d)", r[4]); rd = ST0[min(3, top - int(q[1]))] if q else RD.get(r[4], "Q" if r[4].startswith("Qual") else r[4] if r[4][:1] == "R" else r[4][:3]); w, l = [[pid(t, n, c), n, c] for n, c in zip(r[6], r[7])], [[pid(t, n, c), n, c] for n, c in zip(r[8], r[9])]
        m = dict(t=t, d=g(x), h=x, e=e, n=e[1] if e else re.sub(r" presented by.*| \(.*", "", r[1]), r=rd, w=w, l=l, sc=r[10], note=r[11], b=0, esp=1); M.append(m); seen.setdefault((t, four(r[6] + r[8])), []).append(m)
# men: Jeff Sackmann's archive to 2019 (complete, with statistics), then the draws on Wikipedia (state/dbl_wiki.json, read by dwiki.py) where ESPN has gaps
BACK = {"F": 0, "SF": 1, "QF": 2, "R16": 3, "R32": 4, "R64": 5, "R128": 6}; EDAY = collections.defaultdict(list); num = lambda v: int(float(v)) if v else 0
def guess(e, r, a=None):
    a, b = (d_(e[6]), d_(e[7])) if e else (a, a + dt.timedelta(7)); return max(a, b - dt.timedelta(BACK.get(r, 3) * (2 if (b - a).days > 9 else 1)))
for (t, y, _), L in ESP.items():
    if t == "a" and y <= 2019: g = day([x for x, _ in L]); [EDAY[four(r[6] + r[8])].append((g(x), x)) for x, r in L]
arch = wk = 0
for y in range(2012, 2021):
    f = f"{TH}/data/raw/sackmann-archive/atp/atp_matches_doubles_{y}.csv"; G = collections.defaultdict(list)
    if not os.path.exists(f): continue
    for r in csv.DictReader(open(f, encoding="utf8", errors="replace")):
        if r["tourney_level"] in "GMAFO": G[r["tourney_id"]].append(r)
    for L in G.values():
        h = L[0]["tourney_date"]; a = dt.date(int(h[:4]), int(h[4:6]), int(h[6:8])); e = event("a", y, L[0]["tourney_name"], L[0]["tourney_name"], a, a) or event("a", y, L[0]["tourney_name"], L[0]["tourney_name"], a + dt.timedelta(1), a + dt.timedelta(1))
        if not e: lost.append(("a", y, L[0]["tourney_name"], "archive", len(L)))
        for r in L:
            if not all(plain(r[f"{z}{i}_name"]) for z in ("winner", "loser") for i in (1, 2)): continue
            w, l = ([[pid("a", r[f"{z}{i}_name"], r[f"{z}{i}_ioc"]), r[f"{z}{i}_name"], r[f"{z}{i}_ioc"]] for i in (1, 2)] for z in ("winner", "loser")); d0 = guess(e, r["round"], a); c = [z for z in EDAY.get(four([p[1] for p in w + l]), []) if abs((z[0] - d0).days) <= 9]; d0, h = c[0] if c else (d0, dt.datetime.combine(d0, dt.time()))
            sc = r["score"].strip(); note = "w/o" if re.search("w/?o", sc, re.I) else "ret" if re.search("ret|def", sc, re.I) else 0; sc = re.sub(r"\s*(RET|DEF|W/O).*", "", sc, flags=re.I); q = sc.split()
            if len(q) == 3 and re.match(r"1\d+-\d+$", q[2]): q[2] = f"[{q[2]}]"
            b = [num(r[z + k]) for z in ("w_", "l_") for k in ("ace", "df", "svpt", "1stIn", "1stWon", "2ndWon", "SvGms", "bpSaved", "bpFaced")]
            M.append(dict(t="a", d=d0, h=h, e=e, n=e[1] if e else L[0]["tourney_name"], r=r["round"], w=w, l=l, sc=" ".join(q), note=note, b=b if b[2] and b[11] else 0, mn=num(r["minutes"]) or None)); arch += 1
A20 = {id(m["e"]): 1 for m in M if m["t"] == "a" and m["d"].year == 2020 and not m.get("esp")}; M = [m for m in M if not (m.get("esp") and id(m["e"]) in A20)]
f = os.path.join(ST, "dbl_wiki.json"); WK = json.load(open(f)) if os.path.exists(f) else {}; 
for ti, (y, mon, place, L) in WK.items():
    a = dt.date(y, int(mon[:2]), int(mon[3:])); c = plain(re.sub(r"[,()–|]", " ", place)); C = [e for e in byy[("a", y)] if e[4] not in ("CH", "Team") and abs((d_(e[6]) - a).days) <= 8]; e = next(iter(sorted((e for e in C if plain(e[8]) and plain(e[8]) in c), key=lambda e: abs((d_(e[6]) - a).days))), None) or next((e for e in C if tok(ti) & tok(e[1])), None)
    al = next((v for k, v in {"MercedesCup": "Stuttgart", "Gstaad": "Gstaad", "Atlanta Open": "Atlanta", "Citi Open": "Washington", "Rosmalen": "'s-Hertogenbosch", "Murray River": "Melbourne 2", "Astana Open": "Nur-Sultan", "Sardegna Open": "Sardinia"}.items() if k in ti), None)
    if al: e = next((z for z in byy[("a", y)] if z[1] == al and z[4] not in ("CH", "Team")), e)
    if not e: lost.append(("wiki", y, ti, mon, len(L))); continue
    k = e[0]; old = [m for m in M if m["e"] and m["e"][0] == k]
    if len(old) >= len(L) and any(m["r"] == "F" for m in old): continue
    when = {four([p[1] for p in m["w"] + m["l"]]): m for m in old}; M = [m for m in M if not (m["e"] and m["e"][0] == k)]
    for rd, w, l, sc, note in L:
        w, l = ([[pid("a", n, c), n, c] for n, c in q] for q in (w, l)); o = when.get(four([p[1] for p in w + l])); d0 = o["d"] if o else guess(e, rd); M.append(dict(t="a", d=d0, h=o["h"] if o else dt.datetime.combine(d0, dt.time()), e=e, n=e[1], r=rd, w=w, l=l, sc=sc, note=note, b=0)); wk += 1
have_ = collections.Counter(m["e"][0] for m in M if m["e"] and m["t"] == "a"); fin = {m["e"][0] for m in M if m["e"] and m["r"] == "F"}
MISS = [[e[0], e[1], e[8], e[6]] for e in EV if e[2] == "a" and e[3] >= 2020 and e[4] not in ("CH", "Team") and e[6] < (TODAY - dt.timedelta(14)).isoformat() and (have_[e[0]] < 12 or e[0] not in fin)]
print("archive", arch, "Wikipedia", wk, "men's events still without a full draw", len(MISS), [(m[1], m[0][1:5], have_[m[0]]) for m in MISS][:60]); json.dump(MISS, open(os.path.join(ROOT, "dmiss.json"), "w"), ensure_ascii=False)
# women: statistics, and the matches ESPN does not have
add = got = 0; WR = {"F": "F", "S": "SF", "Q": "QF"}
for f in sorted(glob.glob(os.path.join(ST, "wta", "*.json"))):
    y = int(f[-9:-5]); X = json.load(open(f)); G = collections.defaultdict(list)
    for k, m in X["m"].items():
        if m[0] == "D" and m[3] and all(m[i] in X["pl"] for i in (5, 6, 7, 8)): G[k.split("-")[0]].append(m)
    for i, L in G.items():
        T = [dt.datetime.fromisoformat(m[3]) for m in L]; g = day(T); ev = X["ev"].get(i) or ["", "", "", "", "", "", ""]; e = event("w", y, ev[0], (ev[5] or "").title(), min(map(g, T)), max(map(g, T)))
        for m, x in zip(L, T):
            A, B = [X["pl"][m[5]], X["pl"][m[6]]], [X["pl"][m[7]], X["pl"][m[8]]]; won = m[10]; s = m[12]; c = [z for z in seen.get(("w", four([n for n, _ in A + B])), []) if abs((z["d"] - g(x)).days) <= 2]
            if c:
                z = c[0]; first = four([n for n, _ in A]) == four([n for _, n, _ in z["w"]])
                if s: z["b"] = s if first else s[9:] + s[:9]; got += 1
                if m[4]: z["mn"] = m[4]
                continue
            if m[1] == "Q" or m[11] == "ret" or not re.match(r"\d", m[9] or ""): continue
            sc = re.findall(r"(\d+)-(\d+)(?:\((\d+)\))?", m[9])                                   # the feed writes the winner first; 1-0(4) is a match tie-break
            if sum(int(p) > int(q) for p, q, _ in sc) <= sum(int(p) < int(q) for p, q, _ in sc): continue
            sc = " ".join(f"[{max(10, int(z or 0) + 2)}-{z or 0}]" if k == 2 and (p, q) == ("1", "0") else f"{p}-{q}" + (f"({z})" if z else "") for k, (p, q, z) in enumerate(sc))
            w, l = ([[pid("w", n, c), n, c] for n, c in q] for q in ((A, B) if won else (B, A))); rr = str(m[2]); n = {4: "R32", 3: "R16"}; z = dict(t="w", d=g(x), h=x, e=e, n=e[1] if e else ev[0].split(" - ")[0], r=WR.get(rr, "R16" if rr == "2" else "R32" if rr == "1" else rr), w=w, l=l, sc=sc, note=m[11] if m[11] in ("ret", "w/o") else 0, b=(s if won else s[9:] + s[:9]) if s else 0, mn=m[4]); M.append(z); add += 1
print("doubles", len(M), "without an event of ours", len(lost), lost[:12], "| WTA statistics", got, "matches only there", add)

# men: statistics of the Grand Slams (state/dslam.json, read by dslam.py)
f = os.path.join(ST, "dslam.json"); SL = json.load(open(f)) if os.path.exists(f) else {}; at = {}; sg = same = cmpd = 0
for m in M:
    if m["t"] == "a" and m["e"] and m["e"][4] == "GS": at[(m["e"][0], four([p[1] for p in m["w"] + m["l"]]))] = m
for k, (A, B, st, mn) in SL.items():
    e, y, _ = k.split("-", 2); m = at.get((f"a{y}-{e}", four(A + B)))
    if not m: continue
    v = st if four(A) == four([p[1] for p in m["w"]]) else st[9:] + st[:9]
    if m["b"]: cmpd += 1; same += sum(abs(p - q) <= 1 for p, q in zip(m["b"], v)) / 18
    else: m["b"] = v; sg += 1
    if mn and not m.get("mn"): m["mn"] = mn
print("Grand Slam statistics of the men", sg, "of", len(SL), "| already known", cmpd, "alike", round(same))

# ---------- files ----------
M.sort(key=lambda m: (m["d"], m["h"])); cnt = collections.Counter(p[0] for m in M for p in m["w"] + m["l"]); last = {}
for m in M:
    for p in m["w"] + m["l"]: last[p[0]] = m["d"].year
MEN = collections.defaultdict(list)
for r in csv.DictReader(open(f"{MT}/atp/players.csv", encoding="utf-8-sig", errors="replace")): MEN[" ".join(sorted(plain(r["first_name"] + " " + r["last_name"]).split()))].append(r)
OUT = [i for i in NEW if cnt[i] >= 8 and last[i] >= TODAY.year - 2 or cnt[i] >= 60]; have = {p[0] for p in PL} | set(OUT); PP = collections.defaultdict(list); T, DD = collections.defaultdict(list), collections.defaultdict(list)
lk = lambda p: p[0] if p[0] in have else "~" + p[0]
for m in M:
    e = m["e"]; k = e[0] if e and e[0] in pages else None; sc = m["sc"] + (" ret." if m["note"] == "ret" else "") if m["note"] != "w/o" else "W/O"; dd = m["d"].isoformat()
    for s, o, won in ((m["w"], m["l"], 1), (m["l"], m["w"], 0)):
        for x, y in ((s[0], s[1]), (s[1], s[0])):
            if x[0] in have: PP[x[0]].append((m, [dd, k, m["n"], e[4] if e else None, e[5] if e else None, m["r"], lk(y), lk(o[0]), lk(o[1]), won, sc if won else re.sub(r"(\d+)-(\d+)", r"\2-\1", sc), 0 if not m["b"] else m["b"] if won else m["b"][9:] + m["b"][:9], e[9] if e else None, m.get("mn")]))
    if k: T[k].append(m)
    if (TODAY - m["d"]).days <= 370 and k: DD[dd].append([k, m["h"].strftime("%H:%M"), m["r"], *[[lk(p), p[1], p[2]] for p in m["w"] + m["l"]], sc])
for i, L in PP.items():
    pl = {lk(p): [p[1], p[2]] for m, _ in L for p in m["w"] + m["l"]}; W(f"dp/{i}.json", dict(id=i, pl=pl, m=[r for _, r in reversed(L)]))
for k, L in T.items():
    pl = {lk(p): [p[1], p[2]] for m in L for p in m["w"] + m["l"]}; W(f"dt/{k}.json", dict(pl=pl, m=[[*[lk(p) for p in m["w"] + m["l"]], m["r"], m["sc"] + (" ret." if m["note"] == "ret" else "") if m["note"] != "w/o" else "W/O", m["d"].isoformat(), m["b"]] for m in L]))
for d, L in DD.items(): W(f"dd/{d}.json", L)
rows = []; n = lambda v, lo, hi: int(float(v)) if re.match(r"[\d.]+$", v or "") and lo <= float(v) <= hi else None
for i in OUT:
    nm, cc = NEW[i][:2]; r = MEN.get(" ".join(sorted(plain(nm).split())), []) if i[0] == "a" else []; r = r[0] if len(r) == 1 else {}; dob = r.get("birth_date") or None; age = TODAY.year - int(dob[:4]) - (TODAY.strftime("%m%d") < dob[4:]) if dob and len(dob) == 8 else None; hd = {"R": "R", "L": "L"}.get((r.get("handedness") or "")[:1])
    W(f"p/{i}.json", dict(id=i, n=nm, cc=cc, age=age, dob=dob, hand=hd, bh=None, ht=None, wt=None, pro=n(r.get("turned_pro"), 1980, 2030), birth=r.get("birthplace") or None, res=None, elo=None, titles=0, wo=[], m=[])); rows.append([i, nm, cc, None, None, hd, age, 0, 0])
W("players.json", PL + sorted(rows, key=lambda r: r[1])); print("players with doubles", len(PP), "doubles specialists", len(OUT), "events", len(T), "days", len(DD), "MB", round(sum(os.path.getsize(f) for q in ("dp", "dt", "dd") for f in glob.glob(os.path.join(D, q, "*.json"))) / 1e6, 1))
