"""Who is entered where: data/entries.json, read by the player page to find a player's next tournament.
{"e": [key of the event in next.json…], "p": {player: [[event, how]…]}, "out": {player: [event…]}}; how: "" main draw, "q" qualifying, "?" planned, not confirmed.
Sources: scripts/entries_2027.txt (entry lists copied by hand: tour|start|town|names; * qualifying, - out, + wild card, ? planned), the tournaments'
Wikipedia pages (seeds, wild cards, withdrawals; those starting within three weeks) and the draws of the running tournaments."""
import datetime as dt, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from live import Names, R, ROOT, ST, W, get, plain, safe
TODAY = sys.argv[1]; NX = R("next.json"); PL = R("players.json"); N = Names(PL)
LET = {"atp": "a", "ch": "a", "wta": "w", "125": "w"}
key = lambda z: f"{z[1]}|{z[4]}|{z[0]}"
IN, OUT, TAG, miss = {}, {}, {}, []; HAND = {"": set(), "q": set()}


def put(z, name, how, tag=""):
    t = LET[z[1]]; i = name if name in N.n else N.find(t, name)
    if not i: miss.append(name); return
    k = key(z)
    if tag: TAG[(i, k)] = tag
    if how == "-": OUT.setdefault(i, set()).add(k)
    elif how != "q" or k not in IN.get(i, {}): IN.setdefault(i, {})[k] = how


for l in open(os.path.join(ROOT, "scripts", "entries_2027.txt"), encoding="utf-8"):
    t, start, town, names = l.rstrip("\n").split("|"); tag = "WC" if t[1:] == "+" else ""; how = {"*": "q", "+": ""}.get(t[1:], t[1:])
    z = next((z for z in NX if z[4][:10] == start and plain(town) in plain(z[6]) and (z[1] == "ch" if t[0] == "c" else z[1] == {"a": "atp", "w": "wta"}[t[0]])), None)
    if not z:
        if start >= TODAY: print("  no event for", t, start, town)
        continue
    if how in HAND and not tag: HAND[how].add(key(z))
    for n in names.split(","): put(z, n, how, tag)

# ---------- Wikipedia ----------
WK = "https://en.wikipedia.org/w/api.php"; LINK = re.compile(r"\[\[([^\]|#]+)(?:\|[^\]]*)?\]\]")
lim = (dt.date.fromisoformat(TODAY) + dt.timedelta(21)).isoformat(); near = [z for z in NX if z[4] <= lim and z[5] >= TODAY and z[2] != "Team"]
STOP = set("the by of open tennis cup presented international championships championship tournament atp wta challenger classic bank singles women womens mens".split())


def sections(w):
    """(headings above it, text) for every part of the page"""
    path, out, at = [], [], 0
    for m in list(re.finditer(r"^(=+)\s*(.*?)\s*=+\s*$", w, re.M)) + [None]:
        out.append((" / ".join(x[1] for x in path), w[at:m.start() if m else len(w)]))
        if m: path = [x for x in path if x[0] < len(m.group(1))] + [(len(m.group(1)), re.sub(r"<.*?>", "", m.group(2)))]; at = m.end()
    return out


def pages():
    out = {}
    for y in sorted({z[4][:4] for z in near} | {z[5][:4] for z in near}):
        for c in ("ATP Tour", "WTA Tour", "ATP Challenger Tour", "WTA 125 tournaments"):
            for x in (safe(get, WK, action="query", list="categorymembers", cmtitle=f"Category:{y} {c}", cmlimit=300, format="json") or {}).get("query", {}).get("categorymembers", []):
                if x["title"].startswith(y) and "–" not in x["title"] and not x["title"].endswith("Tour"): out[x["title"]] = y
    return out


def best(title, y):
    w = set(plain(title).split()) - STOP; r = []
    for z in near:
        if z[5][:4] != y: continue
        q = (set(plain(z[0]).split()) | set(plain(z[6]).split())) - STOP; s = len(w & q)
        if s and w <= q: r.append(z)
    return r


for title, y in pages().items():
    Z = best(title, y)
    if not Z: continue
    w = ((safe(get, WK, action="parse", page=title, prop="wikitext", format="json", formatversion=2) or {}).get("parse") or {}).get("wikitext") or ""; c = 0
    for h, txt in sections(w):
        g = h.lower()
        if "singles" not in g or not re.search("entrant|seed|withdraw", g): continue
        ts = "w" if re.search(r"wta|women", g) else "a" if re.search(r"atp|\bmen", g) else None
        E = [z for z in Z if ts is None or LET[z[1]] == ts]
        if len({LET[z[1]] for z in E}) != 1: continue
        z = E[0]; tag = ""; txt = re.sub(r"<ref.*?(?:</ref>|/>)", "", txt, flags=re.S)
        for line in txt.split("\n"):
            if "withdr" in g:
                a, _, b = re.split(r"(→|replaced by)", line, maxsplit=1) if re.search("→|replaced by", line) else (line, "", "")
                for n in LINK.findall(a): put(z, n, "-")
                for n in LINK.findall(b): put(z, n, "")
            else:
                if re.search("received|entered|entry", line): tag = next((v for p, v in (("wild ?card", "WC"), ("protected|special ranking", "PR"), ("special exempt", "SE"), ("lucky loser", "LL"), ("alternate", "Alt"), ("qualif", "Q"), ("next gen|junior", "NG")) if re.search(p, line, re.I)), "")
                for n in LINK.findall(line):
                    if N.find(LET[z[1]], n): put(z, n, "", tag); c += 1
    print("  wiki", title, "->", [key(z) for z in Z], c)

# ---------- published lists: who is no longer on one is out, wild cards stay ----------
def apply(z, M, Q, outs=(), live=False, what=""):
    """M, Q: [[name, tag]]; live: the tour's own list, it beats what Wikipedia says about withdrawals"""
    t, k = LET[z[1]], key(z); ids = {q: {i for i in (N.find(t, n) for n, _ in L) if i} for q, L in (("M", M), ("Q", Q))}; r = sorted(N.n[i][3] or 9999 for i in ids["M"]); cut = r[len(r) * 17 // 20] if r else 0
    gone = {i for i, o in OUT.items() if k in o} if not live else set()
    for n in outs:
        i = N.find(t, n)
        if i and i not in ids["M"] | ids["Q"]: IN.get(i, {}).pop(k, None); OUT.setdefault(i, set()).add(k)
    for i in [i for i, d in IN.items() if k in d]:
        if i in ids["M"] | ids["Q"] or IN[i][k] == "?": continue
        if IN[i][k] == "q":
            if Q: del IN[i][k]
        elif (i, k) in TAG or not M: continue
        else:
            del IN[i][k]; print("   no longer on the list:", k, N.n[i][1], N.n[i][3])
            if (N.n[i][3] or 9999) <= cut: OUT.setdefault(i, set()).add(k)      # in by ranking, so withdrawn
    for L, q, how in ((Q, "Q", "q"), (M, "M", "")):
        for n, tag in L: put(z, n, how, tag if how == "" else "")
        for i in ids[q]:
            if i in gone: IN.get(i, {}).pop(k, None); continue
            if how == "q" and TAG.get((i, k)) == "WC": IN[i][k] = ""; continue   # also on the qualifying list, but has a wild card
            IN[i][k] = how; OUT.get(i, set()).discard(k)
    print("  list", what, k, len(M), len(Q))


# Spazio Tennis and LiveTennis (lists.py): ATP, Challenger, Grand Slams, and the WTA before its own list is out; the newest one of a tournament
f = os.path.join(ST, "lists.json"); LS = list(json.load(open(f)).values()) if os.path.exists(f) else []; lost = []; G = {}
for x in LS:
    day = lambda s: dt.date.fromisoformat(s[:10]); C = [z for z in NX if LET[z[1]] == x["tour"] and (z[1] in ("ch", "125")) >= x["ch"] and (z[1] != "ch" or x["ch"]) and (z[2] == "Grand Slam") == x["slam"] and abs((day(z[4]) - day(x["start"])).days) <= (16 if x["slam"] else 4)]
    c = [z for z in C if x["slam"] or plain(x["town"]) and (plain(x["town"]) in plain(z[6] + " " + z[0]) or plain(z[6].split(",")[0]) in plain(x["town"]))]
    if len(c) == 1: G.setdefault(key(c[0]), (c[0], []))[1].append(x)
    elif x["start"] >= TODAY: lost.append(f'{x["tour"]} {x["start"]} {x["town"]} {x["src"]}')
for k, (z, L) in G.items():
    L.sort(key=lambda x: x["at"]); m = next((x for x in L[::-1] if x["M"]), None); q = next((x for x in L[::-1] if x["Q"]), None)
    if m and m["at"] < "2026-12-30" and k in HAND[""]: m = None          # the lists copied by hand on 30 December are newer
    if q and q["at"] < "2026-12-30" and k in HAND["q"]: q = None
    if m or q: apply(z, m["M"] if m else [], q["Q"] if q else [], m["out"] if m else (), what=(m or q)["src"])
print("lists without a tournament:", sorted(set(lost)))
# the WTA's own ones (watch.py)
for z in NX:
    f = os.path.join(ST, "acc", f"{z[7][0]}{z[5][:4]}-{z[7].split('-', 1)[1]}.json") if z[7] else ""
    if LET[z[1]] != "w" or not os.path.exists(f): continue
    L = json.load(open(f)); apply(z, [[n, ""] for n in L["M"]], [[n, ""] for n in L["Q"]], live=True, what="WTA")

# ---------- draws of the running tournaments ----------
for f in glob.glob(os.path.join(ST, "run", "*.json")):
    ev = os.path.basename(f)[:-5]; p = os.path.join(ROOT, "data", "e", ev + ".json")
    z = next((z for z in NX if z[7] and f"{z[7][0]}{z[5][:4]}-{z[7].split('-', 1)[1]}" == ev), None)
    if not z or not os.path.exists(p) or z[2] == "Team": continue
    e = json.load(open(p)); m = [e["m"][i] for r, L in e.get("md") or [] for i in L if i is not None]
    for how, L in (("", m), ("q", [e["m"][i] for r, L in e.get("qd") or [] for i in L if i is not None])):
        for x in L:
            for i in x[:2]:
                if i in N.n: put(z, i, how)

ks = {k: i for i, k in enumerate(key(z) for z in NX)}; use = sorted({ks[k] for d in list(IN.values()) + list(OUT.values()) for k in d}); at = {i: n for n, i in enumerate(use)}
for i, o in OUT.items():
    for k in o: IN.get(i, {}).pop(k, None)
W("entries.json", dict(e=[key(NX[i]) for i in use], p={i: [[at[ks[k]], h] + ([TAG[(i, k)]] if (i, k) in TAG else []) for k, h in sorted(d.items(), key=lambda x: ks[x[0]])] for i, d in IN.items() if d}, out={i: sorted(at[ks[k]] for k in o) for i, o in OUT.items() if o}))
print("entries:", len(IN), "players,", len(use), "tournaments; not found:", sorted(set(miss)))

# matches only a bookmaker has carry no tournament: the one both players are entered in; without one the match is left out
f = os.path.join(ROOT, "data", "live.json"); live = json.load(open(f)); keep = []
for m in live["matches"]:
    if not m.get("ev"):
        both = [z for z in NX if key(z) in IN.get(m["a"], {}) and key(z) in IN.get(m["b"], {}) and (dt.date.fromisoformat(z[4]) - dt.timedelta(6)).isoformat() <= m["day"] <= z[5]]
        w = set(plain(m.get("evn") or "").split()) - STOP      # the schedule has it, under a name of its own
        both = both or [z for z in NX if w and LET[z[1]] == m["a"][0] and z[7] and (dt.date.fromisoformat(z[4]) - dt.timedelta(8)).isoformat() <= m["day"] <= z[5] and w & ((set(plain(z[0]).split()) | set(plain(z[6]).split())) - STOP)]
        if not both and m.get("evn"): keep.append(m); continue
        if not both or not both[0][7]: print("  left out, no tournament:", m["an"], m["bn"], m["day"]); continue
        z = both[0]; l = z[2]
        m.update(ev=f"{z[7][0]}{z[5][:4]}-{z[7].split('-', 1)[1]}", evn=z[0], s=z[3], lv="GS" if l == "Grand Slam" else "Team" if l == "Team" else "CH" if z[1] == "ch" else re.sub(r"^(ATP|WTA) ", "", l), tour=z[1])
    keep.append(m)
live["matches"] = keep; json.dump(live, open(f, "w"), separators=(",", ":"), ensure_ascii=False)
