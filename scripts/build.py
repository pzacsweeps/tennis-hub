"""Builds the tennis hub's data files from the source archives.
    python3 scripts/build.py <ManTennisData> <tennis-history-data> [today]
Sources: results + box scores ATP/Challenger - msolonskyi/ManTennisData (MIT); WTA results + box scores to June 2026 -
Jeff Sackmann (CC BY-NC-SA); dates, odds (Pinnacle open/close) and later WTA results - Valuebetennis (CC BY 4.0);
altitude - GeoNames (CC BY)."""
import csv, json, os, re, sys, glob, unicodedata, datetime as dt, math, collections, bisect
MT, TH = sys.argv[1], sys.argv[2]
TODAY = dt.date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else dt.date.today()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "data")
SA = os.path.join(TH, "data/raw/sackmann-archive/")
EVENTS_FROM, ACTIVE_FROM = 2021, TODAY - dt.timedelta(days=500)
D = lambda s: dt.date(int(s[:4]), int(s[4:6]), int(s[6:8])) if s and len(s) >= 8 else None
rd = lambda p: csv.DictReader(open(p, encoding="utf-8-sig", errors="replace"))
I = lambda x: int(float(x)) if x not in ("", None) else 0


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z ]", "", re.sub(r"[-'’.]", " ", s)).split()


def key(s): return " ".join(sorted(norm(s)))


def parse(score):
    """'76(4) 36 64 RET' or '7-6(4) 3-6 6-4' (winner first) -> ([(7,6,4),...], retired)"""
    ret = bool(re.search(r"ret|def|w/?o|aban", score, re.I)); sets = []
    for t in re.findall(r"\d+-\d+(?:\(\d+(?:-\d+)?\))?|\b\d{2,4}\b(?:\(\d+\))?", score):
        m = re.match(r"(\d+)-(\d+)(?:\((\d+))?", t) or re.match(r"(\d)(\d)(?:\((\d+)\))?$", t)
        if not m:
            m = re.match(r"(\d)(\d\d)(?:\((\d+)\))?$" if t[0] in "6789" else r"(\d\d)(\d\d?)(?:\((\d+)\))?$", t)          # 10-8, 13-11 style sets without a dash
        if m: sets.append((int(m[1]), int(m[2]), None if m[3] is None else int(m[3])))
    return sets, ret


# ---------------------------------------------------------------- players
P = {}                                                             # id -> info
HAND = {"Right-Handed": "R", "Left-Handed": "L", "Ambidextrous": "A"}
for p in rd(MT + "/atp/players.csv"):
    if p["code"] in ("0", ""): continue
    P["a" + p["code"]] = dict(n=(p["first_name"] + " " + p["last_name"]).strip(), cc=p["citizenship"], dob=p["birth_date"], hand=HAND.get(p["handedness"]),
        bh={"Two-Handed Backhand": 2, "One-Handed Backhand": 1}.get(p["backhand"]), ht=I(p["height"]) if p["height"].isdigit() else None, wt=I(p["weight"]) if p["weight"].isdigit() else None,
        pro=p["turned_pro"] or None, birth=p["birthplace"] or None, res=p["residence"] or None, t="a")
atp_extra = {key(p["name_first"] + " " + p["name_last"]): p for p in rd(SA + "atp/atp_players.csv") if p["dob"] > "19700000"}
for i, p in P.items():                                             # hand / height gaps from the second roster (same name and birth year)
    q = atp_extra.get(key(p["n"]))
    if q and (not p["dob"] or p["dob"][:4] == q["dob"][:4]):
        p["hand"] = p["hand"] or (q["hand"] if q["hand"] in "RLA" and q["hand"] else None); p["ht"] = p["ht"] or (I(q["height"]) or None); p["dob"] = p["dob"] or q["dob"]
for p in rd(SA + "wta/wta_players.csv"):
    P["w" + p["player_id"]] = dict(n=(p["name_first"] + " " + p["name_last"]).strip(), cc=p["ioc"], dob=p["dob"], hand=p["hand"] if p["hand"] in ("R", "L", "A") else None, bh=None,
        ht=I(p["height"]) or None, wt=None, pro=None, birth=None, res=None, t="w")

# ---------------------------------------------------------------- events + matches
E, M, WO = {}, [], []                                                      # event id -> info ; matches
SURF = {"Hard": "H", "Clay": "C", "Grass": "G", "Carpet": "I"}
ALV = {"gs": "GS", "1000": "1000", "atp500": "500", "atp250": "250", "atpFinal": "Finals", "ch100": "CH", "ch50": "CH", "teamCup": "Team", "laverCup": "Team", "nextGen": "NextGen", "og": "Oly"}
S1 = ["aces", "double_faults", "service_points_total", "first_serves_in", "first_serve_points_won", "second_serve_points_won", "service_games_played", "break_points_saved", "break_points_serve_total"]
for t in rd(MT + "/atp/tournaments.csv"):
    if t["series_category_id"] == "laverCup": continue
    s = SURF.get(t["surface"], "H"); s = "I" if s == "H" and t["indoor_outdoor"] == "Indoor" else s
    E["a" + t["id"]] = dict(t="a", n=t["name"], y=int(t["year"]), ser="a" + t["code"], city=t["location"].split(",")[0], cc=t["country_code"], s=s, io=t["indoor_outdoor"], lv=ALV.get(t["series_category_id"], "250"),
        a=D(t["start_dtm"]), b=D(t["finish_dtm"]), dr=I(t["sgl_draw_qty"]), pm=I(t["prize_money"]), cur=t["prize_currency"])
for f in sorted(glob.glob(MT + "/atp/matches_*.csv")):
    for r in rd(f):
        e = "a" + r["tournament_id"]
        if e not in E or r["winner_code"] == "0" or r["loser_code"] == "0": continue
        sets, ret = parse(r["match_score"].replace("(RET)", "RET"))
        if r["match_ret"] == "(W/O)" or "W/O" in r["match_score"]:
            WO.append(dict(e=e, r=r["stadie_id"], w="a" + r["winner_code"], l="a" + r["loser_code"], sc=[], ret=False, wo=1, mn=None, b=None, sw=r["winner_seed"], sl=r["loser_seed"], d=None, o=None)); continue
        if not sets: continue
        box = None
        if I(r["win_service_points_total"]) and I(r["los_service_points_total"]):
            box = [[I(r[k + c]) for c in S1] for k in ("win_", "los_")]
            for z in box: z[3] = min(z[3], z[2])
            for z, k in zip(box, ("win_", "los_")):
                x = [I(r[k + c]) for c in ("winners", "unforced_errors", "net_points_won", "net_points_total", "fastest_first_serves_kmh", "average_first_serves_kmh")]
                if any(x): z += x
        M.append(dict(e=e, r=r["stadie_id"], w="a" + r["winner_code"], l="a" + r["loser_code"], sc=sets, ret=ret, mn=I(r["match_duration"]) or None, b=box, sw=r["winner_seed"], sl=r["loser_seed"], d=None, o=None))
# a few finals are missing there: take them from the other archive, when both semi-final winners are the two finalists
SFW = collections.defaultdict(list); HASF = {m["e"] for m in M if m["r"] == "F"} | {m["e"] for m in WO if m["r"] == "F"}; got = 0
for m in M:
    if m["r"] == "SF": SFW[m["e"]].append(m["w"])
LOST = {(E[e]["y"], frozenset(" ".join(sorted(norm(P[i]["n"]))) for i in v)): (e, v) for e, v in SFW.items() if e not in HASF and len(v) == 2 and E[e]["lv"] != "Team"}
for y in sorted({k[0] for k in LOST}):
    for f in (f"{SA}atp/atp_matches_{y}.csv", f"{SA}atp/atp_matches_qual_chall_{y}.csv"):
        for r in rd(f) if os.path.exists(f) else []:
            if r["round"] != "F": continue
            nw, nl = (" ".join(sorted(norm(r[k + "_name"]))) for k in ("winner", "loser")); k = (y, frozenset((nw, nl)))
            if k in LOST and abs((D(r["tourney_date"]) - E[LOST[k][0]]["a"]).days) < 15:
                e, v = LOST.pop(k); w = next(i for i in v if " ".join(sorted(norm(P[i]["n"]))) == nw); sets, ret = parse(r["score"]); got += 1
                bx = lambda k: [I(r[k + c]) for c in ("ace", "df", "svpt", "1stIn", "1stWon", "2ndWon", "SvGms", "bpSaved", "bpFaced")]
                M.append(dict(e=e, r="F", w=w, l=next(i for i in v if i != w), sc=sets, ret=ret, mn=I(r["minutes"]) or None, b=[bx("w_"), bx("l_")] if I(r["w_svpt"]) and I(r["l_svpt"]) else None, sw="", sl="", d=None, o=None))
for e in E.values():
    if e["n"] == "United Cup": e["lv"] = "Team"
print("missing finals added", got, "still missing", [(E[e]["n"], y) for (y, _), (e, v) in LOST.items()])
WLV = {"G": "GS", "PM": "1000", "P": "500", "I": "250", "C": "125", "F": "Finals", "D": "Team", "O": "Oly", "T1": "1000", "T2": "500", "T3": "250", "T4": "250", "T5": "250", "W": "Team", "CC": "125", "E": None, "J": None}
wbox = lambda r, k: [I(r[k + c]) for c in ("ace", "df", "svpt", "1stIn", "1stWon", "2ndWon", "SvGms", "bpSaved", "bpFaced")]
WTA_END = "0"
for f in sorted(glob.glob(SA + "wta/wta_matches_[12]*.csv") + glob.glob(SA + "wta/wta_matches_qual_itf_[12]*.csv")):
    y = int(f[-8:-4])
    if y < 1999: continue
    for r in rd(f):
        lv = WLV.get(r["tourney_level"])
        if not lv: continue
        sets, ret = parse(r["score"]); wo = "W/O" in r["score"]
        if not sets and not wo: continue
        e = "w" + r["tourney_id"]; d = D(r["tourney_date"]); WTA_END = max(WTA_END, r["tourney_date"])
        if e not in E:
            E[e] = dict(t="w", n=r["tourney_name"], y=y, ser="w" + r["tourney_id"].split("-", 1)[1], city=re.sub(r"( 125)?( \d)?$", "", r["tourney_name"]), cc=None, s=SURF.get(r["surface"], "H"), io=None, lv=lv, a=d, b=None, dr=I(r["draw_size"]), pm=0, cur="")
        elif lv != "125" and E[e]["lv"] == "125": E[e]["lv"] = lv
        for k in ("winner", "loser"):
            i = "w" + r[k + "_id"]; p = P.setdefault(i, dict(n=r[k + "_name"], cc=r[k + "_ioc"], dob="", hand=None, bh=None, ht=None, wt=None, pro=None, birth=None, res=None, t="w"))
            if not p["hand"] and r[k + "_hand"] in ("R", "L"): p["hand"] = r[k + "_hand"]
        if wo: WO.append(dict(e=e, r=r["round"], w="w" + r["winner_id"], l="w" + r["loser_id"], sc=[], ret=False, wo=1, mn=None, b=None, sw=r["winner_seed"], sl=r["loser_seed"], d=None, o=None)); continue
        M.append(dict(e=e, r=r["round"], w="w" + r["winner_id"], l="w" + r["loser_id"], sc=sets, ret=ret, mn=I(r["minutes"]) or None, b=[wbox(r, "w_"), wbox(r, "l_")] if I(r["w_svpt"]) and I(r["l_svpt"]) else None, sw=r["winner_seed"], sl=r["loser_seed"], d=None, o=None))
for e in E.values():
    if e["n"] == "United Cup": e["lv"] = "Team"
seen = set(); u = []
for m in M:                                                        # the WTA files overlap a little
    k = (m["e"], m["r"], m["w"], m["l"])
    if k not in seen: seen.add(k); u.append(m)
M = u; print("matches", len(M), "events", len(E), "WTA archive to", WTA_END)

# ---------------------------------------------------------------- Valuebetennis: exact dates, odds, later WTA results
V = []
for r in rd(TH + "/data/odds/atp_wta_match_odds.csv"):
    c, n = r["categorie"], r["tournoi"]
    if c == "ITF" or not c or "Davis" in c or re.match(r"W\d+ ", n) or not r["vainqueur_id"] or r["genre"] not in ("atp", "wta"): continue
    f = lambda k: float(r[k]) if r[k] else None
    a = r["vainqueur_id"] == r["joueur1_id"]; w, l = ("1", "2") if a else ("2", "1")
    sets, ret = parse(r["score"])
    if not sets: continue
    if not a: sets = [(y, x, z) for x, y, z in sets]                 # the feed writes the score from player 1's side: turn it so the winner leads
    V.append(dict(t=r["genre"][0], d=dt.datetime.fromisoformat(r["date"]), ev=n, eid=r["tournoi_id"], cat=c, s=r["surface"], rd=int(r["tour"] or 0), w=r["joueur" + w], l=r["joueur" + l], wi=r["joueur" + w + "_id"], li=r["joueur" + l + "_id"],
        o=[f(f"cote{w}_ouverture"), f(f"cote{l}_ouverture"), f(f"cote{w}_cloture"), f(f"cote{l}_cloture")], sc=sets, ret=ret, mn=I(r["duree_min"]) or None))
byk = collections.defaultdict(list)                                # by (tour, player key) of the base matches
start = lambda m: E[m["e"]]["a"]
base = [m for m in M if start(m) and start(m).year >= 2020]
for m in base:
    for s in ("w", "l"): byk[(m["e"][0], key(P[m[s]]["n"]))].append(m)
sig = lambda sc: tuple((a, b) for a, b, _ in sc)
alias, votes = {}, collections.defaultdict(collections.Counter)


def near(m, v): d = start(m); return dt.timedelta(-8) <= v["d"].date() - d <= dt.timedelta(24)


def find(v):
    c = None
    for s, i in (("w", "wi"), ("l", "li")):
        pid = alias.get((v["t"], v[i]))
        L = [m for m in (byid.get(pid, []) if pid else byk.get((v["t"], key(v[s])), [])) if near(m, v) and m["o"] is None]
        c = L if c is None else [m for m in c if m in L]
    return c


byid = collections.defaultdict(list)
for m in base: byid[m["w"]].append(m); byid[m["l"]].append(m)
def link(v, m):
    ok = {m["w"], m["l"]}; v["m"] = m; m["o"] = v["o"]; m["d"] = v["d"]; m["v"] = v
    pw = m["w"] if key(P[m["w"]]["n"]) == key(v["w"]) or alias.get((v["t"], v["wi"])) == m["w"] else m["l"] if key(P[m["l"]]["n"]) == key(v["w"]) or alias.get((v["t"], v["wi"])) == m["l"] else None
    if pw == m["l"]: m["o"] = [v["o"][1], v["o"][0], v["o"][3], v["o"][2]]
    if pw: votes[(v["t"], v["wi"])][pw] += 1; votes[(v["t"], v["li"])][(ok - {pw}).pop() if len(ok) > 1 else pw] += 1


# first the matches where the score agrees too; they tell which event of the feed is which event here. The rest may only go to that event.
which = collections.defaultdict(collections.Counter); evof = {}
rev = lambda sc: tuple((b, a) for a, b, _ in sc)
for rnd in range(5):                                               # learn names that are spelt differently from the other side + identical score
    for v in V:
        if v.get("m"): continue
        c = find(v)
        if rnd < 2: c = [m for m in c if sig(v["sc"]) in (sig(m["sc"]), rev(m["sc"]))]
        elif v["eid"] in evof: c = [m for m in c if m["e"] == evof[v["eid"]]]
        if len(c) > 1: c = sorted(c, key=lambda m: abs((start(m) - v["d"].date()).days))[:1]
        if c:
            link(v, c[0]); which[v["eid"]][c[0]["e"]] += 1
            continue
        for a, b, ai, bi, x, y in (("w", "l", "wi", "li", "w", "l"), ("l", "w", "li", "wi", "l", "w")):
            pid = alias.get((v["t"], v[ai])); L = [m for m in (byid.get(pid, []) if pid else byk.get((v["t"], key(v[a])), [])) if near(m, v) and m["o"] is None and sig(m["sc"]) == sig(v["sc"])]
            L = [m for m in L if (m[x] == pid if pid else key(P[m[x]]["n"]) == key(v[a])) and (set(norm(P[m[y]]["n"])) & set(norm(v[b])))]
            if len(L) == 1: votes[(v["t"], v[bi])][L[0][y]] += 2; votes[(v["t"], v[ai])][L[0][x]] += 1
    alias = {k: c.most_common(1)[0][0] for k, c in votes.items()}; evof = {k: c.most_common(1)[0][0] for k, c in which.items() if c.most_common(1)[0][1] >= 3}
    if rnd == 1:                                                   # undo the few that landed in another event with the same score
        for v in V:
            if v.get("m") and v["eid"] in evof and v["m"]["e"] != evof[v["eid"]]: v["m"].update(o=None, d=None, v=None); del v["m"]
linked = sum("m" in v for v in V); print("odds rows", len(V), "linked", linked)
print("  unlinked by year", collections.Counter((v["t"], v["d"].year) for v in V if "m" not in v))

# WTA events after the archive ends: built from the feed. Series and city come from the same tournament in earlier years.
ser = collections.defaultdict(collections.Counter); tail = lambda n: n.split(" - ")[-1].strip()
for v in V:
    if v["t"] == "w" and v.get("m"): ser[(tail(v["ev"]), v["cat"])][E[v["m"]["e"]]["ser"]] += 1
nam = {key(p["n"]): i for i, p in P.items() if p["t"] == "w" and p["dob"] > "19800000"}
VS = {"dur": "H", "dur intérieur": "I", "moquette intérieur": "I", "terre battue": "C", "gazon": "G"}
VL = {"Main tour": "250", "Masters": "1000", "Grand Chelem": "GS", "Challenger": "125"}
prev = {}
for e in E.values():
    if e["t"] == "w" and e["y"] < TODAY.year: prev[(e["ser"])] = e if e["ser"] not in prev or prev[e["ser"]]["y"] < e["y"] else prev[e["ser"]]
have = {e["ser"] for e in E.values() if e["t"] == "w" and e["y"] == TODAY.year}
new = collections.defaultdict(list)
for v in V:
    if v["t"] == "w" and "m" not in v and v["d"].date() > D(WTA_END) - dt.timedelta(9): new[v["eid"]].append(v)
unk = collections.Counter(); byeid = collections.defaultdict(list)
for v in V: byeid[v["eid"]].append(v)
for eid, L in new.items():
    if len(L) < 15 and "Finals" not in L[0]["ev"]: continue
    n, city = L[0]["ev"], tail(L[0]["ev"]); s = ser.get((city, L[0]["cat"])); sid = s.most_common(1)[0][0] if s else "wv" + re.sub(r"\W", "", city.lower()) + L[0]["cat"][0].lower()
    old = prev.get(sid); lv = VL[L[0]["cat"]]
    if lv == "250" and old and old["lv"] in ("500", "250"): lv = old["lv"]
    if "Finals" in n and "WTA" in n: lv = "Finals"; old = max((x for x in E.values() if x["t"] == "w" and x["lv"] == "Finals"), key=lambda x: x["y"], default=None); sid = old["ser"] if old else "w808"
    e = f"w{L[0]['d'].year}-{sid[1:]}"
    if e in E and E[e]["b"] is None and any(m["e"] == e for m in M[-40000:]) and not any(m["e"] == e and m["r"] == "F" for m in M):
        for m in [m for m in M if m["e"] == e]: pass
    elif e in E: e += "b"
    if e not in E:
        E[e] = dict(t="w", n=n.split(" - ")[0], y=L[0]["d"].year, ser=sid, city=city, cc=None, s=VS.get(L[0]["s"], "H"), io=None, lv=lv, a=min(v["d"] for v in L).date(), b=None, dr=0, pm=0, cur="")
    main = sorted({v["rd"] for v in byeid[eid] if 4 <= v["rd"] <= 8}); names = {9: "QF", 10: "SF", 12: "F", 1: "Q1", 2: "Q2", 3: "Q3", 0: "Q1"}
    for i, c in enumerate(reversed(main)): names[c] = ["R16", "R32", "R64", "R128"][min(i, 3)]
    if lv == "Finals": names = {10: "SF", 12: "F"}
    for v in L:
        ids = [alias.get(("w", v[k])) or nam.get(key(v[s])) for k, s in (("wi", "w"), ("li", "l"))]
        for j, s in ((0, "w"), (1, "l")):
            if not ids[j]:
                unk[v[s]] += 1; ids[j] = "wv" + v[s + "i"]; P.setdefault(ids[j], dict(n=v[s], cc=None, dob="", hand=None, bh=None, ht=None, wt=None, pro=None, birth=None, res=None, t="w"))
        k = (e, names.get(v["rd"], "RR"), *ids)
        if k in seen: continue
        seen.add(k); M.append(dict(e=e, r=k[1], w=ids[0], l=ids[1], sc=v["sc"], ret=v["ret"], mn=v["mn"], b=None, sw="", sl="", d=v["d"], o=v["o"], v=v, feed=1))
print("later WTA events", len(new), "players not in the roster", len(unk), unk.most_common(5), "matches now", len(M))

# draw pages saved by live.py (state/draws): complete the matches the feed left out and the scores it cut short
sys.path.insert(0, os.path.join(ROOT, "scripts")); from live import score as wscore
names = {}
for i, p in P.items(): names.setdefault((p["t"], " ".join(sorted(norm(p["n"])))), i)
fixed = added_w = 0; bye = collections.defaultdict(list)
for m in M:
    if m.get("feed"): bye[m["e"]].append(m)
for e, L in bye.items():
    f = os.path.join(ROOT, "state", "draws", e + ".json")
    if not os.path.exists(f): continue
    at = {frozenset((m["w"], m["l"])): m for m in L}; dr = json.load(open(f))
    for r, x, y in [(r, x, y) for part in dr[:2] for r, ms in part.items() for x, y in ms if x and y]:
        won, sc, ret = wscore(x, y)
        if won is None: continue
        i, j = (names.get((e[0], " ".join(sorted(norm(z[0]))))) for z in ((x, y) if won == 0 else (y, x)))
        if not i or not j: continue
        m = at.get(frozenset((i, j)))
        if m and (m["sc"] != sc or m["w"] != i) and sc:
            if m["w"] != i: m["o"] = [m["o"][1], m["o"][0], m["o"][3], m["o"][2]] if m["o"] else None
            m.update(w=i, l=j, sc=sc, ret=ret, r=r); fixed += 1
        elif not m: M.append(dict(e=e, r=r, w=i, l=j, sc=sc, ret=ret, wo=not sc, mn=None, b=None, sw="", sl="", d=None, o=None, feed=1)); added_w += 1
print("from draw pages: scores corrected", fixed, "matches added", added_w)

# tournaments of the last weeks: finished matches from the draw pages (state/run, saved by live.py) and from ESPN (state/res.json, days.py) that the archives do not have yet
_f = os.path.join(ROOT, "state", "run"); RUN = {f[:-5]: json.load(open(os.path.join(_f, f))) for f in (os.listdir(_f) if os.path.isdir(_f) else [])}; _f = os.path.join(ROOT, "state", "res.json"); RES = json.load(open(_f)) if os.path.exists(_f) else {}
_w = lambda s: " ".join(norm(s or "")); _id = lambda s: dt.date.fromisoformat(s); GO = {}; now_e = 0
for k, r in RUN.items():
    a, b = _id(r["a"]), _id(r["b"]); x = k if k in E else next((i for i, e in E.items() if e["t"] == r["t"] and e["y"] == r["y"] and e["a"] and abs((e["a"] - a).days) <= 4 and _w(e["city"]) == _w(r["city"]) and (e["lv"] in ("CH", "125")) == (r["lv"] in ("CH", "125"))), None)
    if not x:
        x = k; now_e += 1; old = max((e for e in E.values() if e["ser"] == k[0] + k.split("-", 1)[1]), key=lambda e: e["y"], default={})
        E[k] = dict(t=r["t"], n=r["n"], y=r["y"], ser=k[0] + k.split("-", 1)[1], city=r["city"], cc=old.get("cc"), s=r["s"], io=old.get("io"), lv=r["lv"], a=a, b=b, dr=r["dr"] or old.get("dr") or 0, pm=0, cur="")
    GO[x] = r
_h = collections.defaultdict(dict); _full = set()
for m in M + WO:
    if m["e"] in E and E[m["e"]]["y"] >= TODAY.year - 1:
        _h[m["e"]][frozenset((m["w"], m["l"], m["r"] in ("Q1", "Q2", "Q3")))] = m       # a lucky loser can meet the same man twice
        if m["r"] == "F": _full.add(m["e"])
_nm = lambda n: [i for i in _nx.get(" ".join(sorted(norm(n))), [])]; _nx = collections.defaultdict(list)
for i, p in P.items(): _nx[" ".join(sorted(norm(p["n"])))].append(i)
def _who(t, n, cc):
    c = [i for i in _nm(n) if i[0] == t]; i = max(c, key=lambda i: (i in _act, _cnt[i]), default=None)      # two entries of one name: the one who plays more
    if not i:                                                       # Holger Rune = Holger Vitus Nodskov Rune, Schwaerzler = Schwarzler; only among the players of the last two years
        u = {re.sub("([aou])e", r"\1", x) for x in norm(n)}; c = [i for i, v in _act.items() if i[0] == t and len(u & v) >= 2 and (u <= v or v <= u)]; i = c[0] if len(c) == 1 else None
    if not i: _new[n] += 1; i = t + "x" + "".join(norm(n)); P.setdefault(i, dict(n=n, cc=cc or None, dob="", hand=None, bh=None, ht=None, wt=None, pro=None, birth=None, res=None, t=t))
    return i
_cnt = collections.Counter(i for m in M if m["e"] in E and E[m["e"]]["y"] >= TODAY.year - 1 for i in (m["w"], m["l"]))
_act = {i: {re.sub("([aou])e", r"\1", x) for x in norm(P[i]["n"])} for i in {i for m in M if m["e"] in E and E[m["e"]]["y"] >= TODAY.year - 1 for i in (m["w"], m["l"])} if P.get(i)}
_c = collections.Counter(); _new = collections.Counter(); _last = [None]
def _add(e, r, t, w, l, sc, ret, wo, src):
    _last[0] = None
    if e in _full: return                                           # the archive has the whole tournament
    i, j = _who(t, *w), _who(t, *l); k = frozenset((i, j, r in ("Q1", "Q2", "Q3"))); _last[0] = _h[e].get(k)
    if i == j or k in _h[e] or not (sc or wo): return
    m = dict(e=e, r=r, w=i, l=j, sc=sc, ret=ret, wo=int(not sc), mn=None, b=None, sw="", sl="", d=None, o=None, feed=1); (M if sc else WO).append(m); _h[e][k] = _last[0] = m; _c[src] += 1
for e, r in GO.items():
    for part in r.get("draw") or []:
        for rd_, ms in part.items():
            for x, y in ms:
                if not x or not y: continue
                won, sc, ret = wscore(x, y)
                if won is not None: w, l = (x, y) if won == 0 else (y, x); _add(e, rd_, r["t"], w[:2], l[:2], sc, ret, not sc, "draws")
_g = {"open", "international", "tennis", "championships", "championship", "masters", "the", "cup", "atp", "wta", "presented", "by", "classic"}; _lost = collections.Counter()
for ev, place, t, r, d, w, l, sc, note in RES.values():
    if ev == "United Cup":                                          # not at ESPN (united.py); its page starts with the first result
        k = f"{t}{(_id(d[:10]) + dt.timedelta(5)).year}-9900"; cal_ = {x[0]: x for x in json.load(open(os.path.join(ROOT, "state", "calendar.json")))}
        if k not in E and k in cal_:
            old = max((e for e in E.values() if e["ser"] == t + "9900"), key=lambda e: e["y"], default={}); E[k] = dict(t=t, n="United Cup", y=int(k[1:5]), ser=t + "9900", city=old.get("city") or "Sydney", cc=old.get("cc"), s="H", io=old.get("io"), lv="Team", a=_id(cal_[k][1]), b=_id(cal_[k][2]), dr=old.get("dr") or 18, pm=0, cur="")
        if k in E:
            n0 = len(M); _add(k, r, t, w, l, [] if note == "w/o" else parse(sc)[0], note == "ret", note == "w/o", "Wikipedia")
            for m in M[n0:]: m["d"] = dt.datetime.combine(_id(d[:10]), dt.time())
            continue
    d = _id(d[:10]); C = [k for k, e in E.items() if e["t"] == t and e["y"] in (d.year, d.year + 1) and e["a"] and e["lv"] != "CH" and e["a"] - dt.timedelta(8) <= d <= (e["b"] or e["a"] + dt.timedelta(9)) + dt.timedelta(1)]; c = _w(place.split(",")[0]); n = set(norm(ev)) - _g
    e = next((k for k in C if c and (_w(E[k]["city"]) == c or c in _w(E[k]["n"]))), None) or next((k for k in C if n & (set(norm(E[k]["n"] + " " + E[k]["city"])) - _g)), None)
    if not e: _lost[ev] += 1; continue
    if r[:5] == "Round": z = math.ceil(math.log2(max(E[e]["dr"] or 32, 8))) - int(r[-1]) + 1; r = f"R{2 ** z}" if z >= 4 else "R16"
    q, ret = parse(re.sub(r"[\[\]]", "", sc)) if sc else ([], False); _add(e, r, t, w, l, [] if note == "w/o" else q, note == "ret", note == "w/o", "ESPN")
    if _last[0] and not _last[0]["d"]: _last[0]["d"] = dt.datetime.combine(d, dt.time())      # ESPN's day, corrected below when the names match
print("tournaments on now or just over", len(RUN), "new", now_e, "matches not in the archives yet", dict(_c), "ESPN events not ours", dict(_lost), "new players", dict(_new))

# the feed can stop before the end of a match and then name the wrong winner. Whoever plays the next round won this one.
NEXT = {"Q1": "Q2", "Q2": "Q3", "R128": "R64", "R64": "R32", "R32": "R16", "R16": "QF", "QF": "SF", "SF": "F"}
where = collections.defaultdict(set); swaps = inc = 0
for m in M:
    for x in (m["w"], m["l"]): where[(m["e"], x)].add(m["r"])


def ended(a, b): a, b = max(a, b), min(a, b); return (a == 6 and b <= 4) or (a == 7 and b in (5, 6)) or a >= 10


for m in M:
    if not m.get("feed"): continue
    nx = NEXT.get(m["r"])
    if nx and nx in where[(m["e"], m["l"])] and nx not in where[(m["e"], m["w"])]:
        m["w"], m["l"] = m["l"], m["w"]; m["sc"] = [(b, a, t) for a, b, t in m["sc"]]; m["o"] = [m["o"][1], m["o"][0], m["o"][3], m["o"][2]] if m["o"] else None; swaps += 1
    if not m["ret"]:
        done = [x for x in m["sc"] if ended(x[0], x[1])]; won = sum(a > b for a, b, _ in done)
        if won < 2: m["inc"] = 1; inc += 1
print("winners corrected from the next round", swaps, "unfinished scores", inc, "of", sum(1 for m in M if m.get("feed")))
# the real day of tour matches (state/days, read from ESPN by days.py); the odds list was often a day early and has gaps
import unicodedata as _u
_pl = lambda x: re.sub(r"[^a-z ]", "", _u.normalize("NFD", (x or "").replace("ł", "l").replace("ø", "o").replace("đ", "d").replace("-", " ")).encode("ascii", "ignore").decode().lower()).split()
_k = lambda n: {n[0][0] + n[-1], n[-1][0] + n[0], "".join(sorted(n))} if n else {"?"}      # Zheng Qinwen = Qinwen Zheng
DAY = collections.defaultdict(list)
for f in glob.glob(os.path.join(ROOT, "state", "days", "*.json")):
    y = int(f[-9:-5])
    for k, L in json.load(open(f)).items():
        a, b = (_k(x.split()) for x in k.split("|")); L = [dt.datetime(y, int(z[:2]), int(z[2:4]), int(z[4:])) for z in L]
        for q in {frozenset((i, j)) for i in a for j in b}: DAY[q] += L
_ev = collections.defaultdict(list)
for m in M:
    e = E.get(m["e"])
    if not e or not e["a"] or not DAY: continue
    lo, hi = e["a"] - dt.timedelta(3), (e["b"] or e["a"] + dt.timedelta(15)) + dt.timedelta(2); _a, _b = (_k(_pl(P[i]["n"])) for i in (m["w"], m["l"])); c = [d for d in {d for i in _a for j in _b for d in DAY.get(frozenset((i, j)), [])} if lo <= d.date() <= hi]
    if m["d"]: c = [d for d in c if abs((d.date() - m["d"].date()).days) <= 3]; c = sorted(c, key=lambda d: abs(d - m["d"]))[:1]
    if len({d.date() for d in c}) == 1: _ev[m["e"]].append((m, c[0]))
_n = [0, 0]
for L in _ev.values():
    h = [d.hour for _, d in L]; n = lambda *r: sum(x in r for x in h); west = n(19, 20, 21, 22, 23) > n(5, 6, 7, 8, 9, 10); east = not west and n(0, 1, 2, 3, 4) > .2 * len(h)
    for m, d in L:                                                 # UTC -> the day at the tournament
        x = d.date() + dt.timedelta(-1 if west and d.hour <= 7 else 1 if east and d.hour >= 21 else 0)
        if not m["d"]: m["d"] = dt.datetime.combine(x, dt.time()); _n[0] += 1
        elif m["d"].date() != x: m["d"] = dt.datetime.combine(x, m["d"].time()); _n[1] += 1
print("match days: filled", _n[0], "corrected", _n[1], "still without", sum(1 for m in M if not m["d"] and m["e"] in E and E[m["e"]]["y"] >= 2021))
# closing odds (average of the bookmakers, opening price beside it) and statistics of tour matches since 2025: minmaxxxer/atp-wta-matches-with-odds (CC BY 4.0), new every Monday
HF = os.environ.get("HF", "/tmp/hf"); _p = {}
if os.path.exists(HF + "/players.csv"): _p = {r["player_id"]: r["full_name"] for r in rd(HF + "/players.csv")}
_q = collections.defaultdict(list); _c = collections.Counter()
for f in glob.glob(HF + "/*_matches_*.csv"):
    t = os.path.basename(f)[0]
    for r in rd(f):
        z = [_k(_pl(_p.get(r[x + "_id"]) or "")) | {_pl(r[x + "_name"])[-1][0] + _pl(r[x + "_name"])[0], _pl(r[x + "_name"])[-1][0] + _pl(r[x + "_name"])[-2]} if len(_pl(r[x + "_name"])) > 1 else {"?"} for x in ("winner", "loser")]; r["_d"] = dt.datetime.fromisoformat(r["start_time_utc"][:16]) if r["start_time_utc"] else D(r["tourney_date"]); r["_d"] = r["_d"] if isinstance(r["_d"], dt.datetime) else dt.datetime.combine(r["_d"], dt.time())
        for i in z[0]:
            for j in z[1]: _q[(t, i, j)].append(r)
OLOG = json.load(open(os.path.join(ROOT, "state", "odds_log.json"))) if os.path.exists(os.path.join(ROOT, "state", "odds_log.json")) else {}
LOGK = collections.defaultdict(list)
for k, v in OLOG.items(): LOGK[tuple(k.split("|")[:2])].append((k[-10:], v))
for m in M:
    e = E.get(m["e"])
    if not e or not e["a"] or e["y"] < 2025: continue
    u = m["d"].date() if m["d"] else None; lo, hi = (u - dt.timedelta(2), u + dt.timedelta(2)) if u else (e["a"] - dt.timedelta(2), (e["b"] or e["a"] + dt.timedelta(15)) + dt.timedelta(2)); a, b = (_k(_pl(P[i]["n"])) for i in (m["w"], m["l"])); big = e["lv"] not in ("CH", "125") and not re.match(r"Q\d", m["r"]); _c["tour"] += big
    c = {r["match_id"]: r for i in a for j in b for r in _q.get((e["t"], i, j), []) if lo <= r["_d"].date() <= hi}
    if len(c) == 1:
        r = next(iter(c.values())); f = lambda x: float(r[x]) if r[x] else None; p0, p1, g = f("winner_open_prob"), f("winner_close_prob"), 1 + (f("margin_pct") or 5) / 100; _c["found"] += big
        if p1 and 0 < p1 < 1: z = lambda q: round(max(1.01, 1 / (q * g)), 2); m["o"] = [z(p0) if p0 and 0 < p0 < 1 else None, z(1 - p0) if p0 and 0 < p0 < 1 else None, z(p1), z(1 - p1)]; m["oa"] = 1; _c["odds"] += big
        if not m["b"] and I(r["w_svpt"]) and I(r["l_svpt"]): m["b"] = [[I(r[x + k]) or 0 for k in ("ace", "df", "svpt", "1stIn", "1stWon", "2ndWon", "SvGms", "bpSaved", "bpFaced")] for x in ("w_", "l_")]; _c["stats"] += 1
        if not m["mn"]: m["mn"] = I(r["minutes"]) or None
        if m.get("inc") and not re.search("ret|w/?o|def", r["score"] or "", re.I):    # a score cut short in the other source
            q = [(int(x), int(y), int(z) if z else None) for x, y, z in re.findall(r"(\d+)-(\d+)(?:\((\d+)\))?", r["score"] or "")]
            if sum(x > y for x, y, _ in q) >= 2 > sum(x < y for x, y, _ in q): m["sc"] = q; del m["inc"]; _c["scores completed"] += 1
        if not m["d"]: m["d"] = dt.datetime.combine(r["_d"].date(), dt.time())
    elif not m["o"]:                                               # our own price log (Unibet), kept since 29 Dec 2026
        x = [v for d, v in LOGK.get(tuple(sorted((m["w"], m["l"]))), []) if lo <= dt.date.fromisoformat(d) <= hi]
        if x: o, n = x[0]; m["o"] = [o.get(m["w"]), o.get(m["l"]), n.get(m["w"]), n.get(m["l"])]; m["oa"] = 1; _c["own log"] += 1
print("odds and statistics since 2025", dict(_c))
# the WTA's own statistics (state/wta, read by wta.py): every tour match of the women since 2021
_q = collections.defaultdict(list); _c = collections.Counter(); _chk = []
for f in glob.glob(os.path.join(ROOT, "state", "wta", "*.json")):
    x = json.load(open(f))
    for k, r in x["m"].items():
        if r[0] != "S" or r[5] not in x["pl"] or r[7] not in x["pl"] or not r[3]: continue
        d = dt.datetime.fromisoformat(r[3]); c = x["ev"][k.split("-")[0]]; _c["feed"] += 1
        if d.hour <= 7 and re.search(r"USA|UNITED STATES|CANADA|MEXICO|COLOMBIA|CHILE|ARGENTINA|BRAZIL", (c[6] or "").upper()): d -= dt.timedelta(1)
        A, B = (_pl(x["pl"][i][0]) for i in (r[5], r[7])); q = (k, d, r, A)
        for i in _k(A):
            for j in _k(B): _q[(i, j)].append((*q, 0)); _q[(j, i)].append((*q, 1))
for m in M:
    e = E.get(m["e"])
    if not e or not e["a"] or e["t"] != "w" or e["y"] < 2020 or not _q: continue
    u = m["d"].date() if m["d"] else None; lo, hi = (u - dt.timedelta(2), u + dt.timedelta(2)) if u else (e["a"] - dt.timedelta(3), (e["b"] or e["a"] + dt.timedelta(15)) + dt.timedelta(2))
    c = {r[0]: r for i in _k(_pl(P[m["w"]]["n"])) for j in _k(_pl(P[m["l"]]["n"])) for r in _q.get((i, j), []) if lo <= r[1].date() <= hi}
    if len(c) != 1: _c["no single match" if c else "not in the feed"] += 1; continue
    _, d, r, _, turned = next(iter(c.values())); _c["found"] += 1; b = r[12]
    if b:
        b = [b[9:], b[:9]] if turned else [b[:9], b[9:]]
        if m["b"] and m["b"][0] and m["b"][1]: _chk.append(m["b"][0][:9] == b[0] and m["b"][1][:9] == b[1]); _c["same service points"] += m["b"][0][2] == b[0][2]; _ex = (m["b"], b)
        else: m["b"] = b; _c["stats added"] += 1
    if m.get("inc") and r[11] not in ("ret", "w/o"):              # a score cut short in the other source; the feed writes the winner first
        q = [(int(x), int(y), int(z) if z else None) for x, y, z in re.findall(r"(\d+)-(\d+)(?:\((\d+)\))?", r[9] or "")]
        if len(q) >= 2 and sum(x > y for x, y, _ in q) == 2: m["sc"] = q; del m["inc"]; _c["scores completed"] += 1
    if not m["mn"] and r[4]: m["mn"] = r[4]
    if not m["d"]: m["d"] = dt.datetime.combine(d.date(), dt.time()); _c["day added"] += 1
print("WTA feed", dict(_c), "statistics equal to the other source", sum(_chk), "of", len(_chk), _ex if _chk else "")
# event country, indoor flag, end date from what we know
byev = collections.defaultdict(list)
for m in M: byev[m["e"]].append(m)
for m in WO:
    m["day"] = E[m["e"]]["a"] if m["e"] in E else None
    if m["e"] in byev: P.setdefault(m["w"], None); byev[m["e"]].append(m)
for k in byev: byev[k] = [m for m in byev[k] if P.get(m["w"]) and P.get(m["l"])]
E = {k: e for k, e in E.items() if k in byev and e["a"]}; M = [m for m in M if m["e"] in E]
for k, e in E.items():
    L = byev[k]; s = collections.Counter(VS.get(m["v"]["s"]) for m in L if m.get("v")).most_common(1)
    if s and s[0][0] and e["s"] in "HI" and s[0][0] in "HI": e["s"] = s[0][0]
    ds = [m["d"].date() for m in L if m["d"]]
    if ds and 0 < (e["a"] - min(ds)).days < 9: e["a"] = min(ds)
    fd = [m["d"].date() for m in L if m["r"] == "F" and m["d"]]
    e["b"] = fd[-1] if fd else e["b"] or e["a"] + dt.timedelta(13 if e["lv"] in ("GS", "1000") else 7)
RO = {"Q1": 1, "Q2": 2, "Q3": 3, "BR": 9, "RR": 5, "R128": 4, "R64": 5, "R32": 6, "R16": 7, "QF": 8, "SF": 9, "F": 10}
BACK = {"F": 0, "BR": 0, "SF": 1, "QF": 2, "R16": 3, "R32": 4, "R64": 5, "R128": 6, "RR": 3, "Q3": 7, "Q2": 8, "Q1": 9}


def when(m):                                                       # no date in the source: count back from the final
    if m["d"]: return m["d"].date()
    e = E[m["e"]]; k = BACK.get(m["r"], 3); return min(max(e["a"], e["b"] - dt.timedelta(k * (2 if (e["b"] - e["a"]).days > 9 else 1))), max(TODAY, e["a"]))


M.sort(key=lambda m: (when(m), E[m["e"]]["a"], RO.get(m["r"], 5)))
import pickle
if os.environ.get("CACHE"): pickle.dump((P, E, M), open(os.environ["CACHE"], "wb"))
exec(open(os.path.join(ROOT, "scripts", "build2.py")).read())
