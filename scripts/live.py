"""Runs after build.py: draws of the tournaments on now or about to start (Wikipedia), today's and tomorrow's matches (ESPN)
and match prices, first seen and current (The Odds API when ODDS_API_KEY is set, otherwise Kalshi).
Writes data/live.json, the pages of the running events, and state/odds.json (first prices, kept between runs)."""
import collections, datetime as dt, json, os, random, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from books import unibet, bovada, turn
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(ROOT, "data"); ST = os.path.join(ROOT, "state")
UA = {"User-Agent": "tennis-hub/1.0 (https://github.com/pzacsweeps/tennis-hub)", "Accept": "application/json"}


def get(url, **q):
    wiki_ = "wikipedia.org" in url
    for n in range(4):
        if wiki_: time.sleep(1.5)                                    # Wikipedia limits shared addresses such as GitHub's: go slowly, wait when told to
        try:
            with urllib.request.urlopen(urllib.request.Request(url + ("?" + urllib.parse.urlencode(q) if q else ""), headers=UA), timeout=30) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 or n == 3: raise
            time.sleep(min(60, int(e.headers.get("Retry-After") or 0) or 15 * (n + 1)))


def safe(f, *a, **k):
    try: return f(*a, **k)
    except Exception as e: print("  skipped", getattr(f, "__name__", f), str(a)[:80], type(e).__name__, str(e)[:120]); return None


R = lambda p: json.load(open(os.path.join(D, p)))
W = lambda p, x: json.dump(x, open(os.path.join(D, p), "w"), separators=(",", ":"), ensure_ascii=False)
plain = lambda s: re.sub(r"[^a-z ]", "", unicodedata.normalize("NFD", (s or "").replace("ł", "l").replace("ø", "o").replace("đ", "d").replace("-", " ")).encode("ascii", "ignore").decode().lower()).strip()


class Names:
    def __init__(s, players):
        s.full, s.last = {}, collections.defaultdict(list); s.n = {}
        for p in sorted(players, key=lambda p: ("wd-" in p[0], p[3] or 9999)):      # two entries of one name: the one with a ranking
            t = p[0][0]; w = plain(p[1]).split(); s.full.setdefault((t, " ".join(sorted(w))), p[0]); s.n[p[0]] = p
            for i in range(1, len(w)): s.last[(t, w[0][:1], " ".join(w[i:]))].append(p[0])

    def find(s, t, name):
        w = plain(re.sub(r"\(.*?\)", "", name)).split()
        if not w: return None
        i = s.full.get((t, " ".join(sorted(w))))
        if i and "wd-" not in i: return i
        if not hasattr(s, "sq"):                                 # "Xinyu Wang", "Wang Xinyu" and "Xin Yu Wang" are one
            s.sq = {}
            for p in s.n.values():
                v = plain(p[1]).split()
                if "wd-" not in p[0]:
                    for q in range(len(v)): s.sq.setdefault((p[0][0], "".join(v[q:] + v[:q])), p[0])
        i = s.sq.get((t, "".join(w))) or i
        if i: return i
        c = s.last.get((t, w[0][:1], " ".join(w[1:]))) or []
        if len(c) == 1: return c[0]
        c = [i for (g, k), i in s.full.items() if g == t and len(w) > 1 and set(w) <= set(k.split())]      # "Daniel Mérida" for "Daniel Merida Aguilar"
        if len(c) != 1: c = [i for (g, k), i in s.full.items() if g == t and len(k.split()) > 1 and len(w) > 2 and set(k.split()) < set(w)]
        return c[0] if len(c) == 1 else None


# ---------- Wikipedia draw pages ----------
def templates(txt):
    """the {{…Bracket…}} blocks of a page, in order, with the heading they stand under"""
    for m in re.finditer(r"\{\{\s*(\d+)TeamBracket[^|\n}]*", txt):
        k, i = 0, m.start()
        while i < len(txt):
            if txt.startswith("{{", i): k += 1; i += 2; continue
            if txt.startswith("}}", i):
                k -= 1; i += 2
                if not k: break
                continue
            i += 1
        h = re.findall(r"^==([^=].*?)==\s*$", txt[:m.start()], re.M); yield int(m.group(1)), txt[m.start():i], h[-1].strip() if h else ""


def bracket(size, block):
    """-> list of rounds; each round is a list of (side1, side2), side = (name, country, seed, won, [games…]) or None"""
    f = dict((a, b.strip()) for a, b in re.findall(r"\|\s*(RD\d+-(?:seed|team|score)[\d-]+)\s*=(.*?)(?=\n\s*\||\|\s*RD\d+-|\n\}\}|\}\}\s*$)", block, re.S)); out = []
    n, r = size, 1
    while n >= 2:
        L = []
        for i in range(1, n + 1):
            g = lambda k, suf="": next((f[x] for x in (f"RD{r}-{k}{i:02d}{suf}", f"RD{r}-{k}{i}{suf}") if x in f), "")
            t = g("team"); m = re.search(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]", t); nm = re.sub(r"\s*\(.*?\)", "", m.group(1)) if m else re.sub(r"\{\{.*?\}\}|'''|<.*?>|&nbsp;", "", t).strip()
            c = re.search(r"\{\{flagicon\|([A-Z]{3})", t); sets = []
            for s in range(1, 6):
                v = re.sub(r"'''|&nbsp;", "", g("score", f"-{s}")).strip(); q = re.match(r"(\d+)(?:<sup>(\d+)</sup>)?", v)
                if q: sets.append((int(q.group(1)), int(q.group(2)) if q.group(2) else None, "r" in v[q.end():]))
                elif "w/o" in v.lower(): sets.append("wo")
            sd = re.sub(r"'''|&nbsp;|\{\{.*?\}\}", "", g("seed")).strip()
            L.append(None if not nm or nm.lower() in ("bye", "tbd", "qualifier") else (nm, c.group(1) if c else None, sd or None, "'''" in t, sets))
        out.append([(L[j], L[j + 1]) for j in range(0, n, 2)]); n //= 2; r += 1
    return out


def draws(txt):
    """main draw and qualifying draw as {round name: [(side1, side2)…]}"""
    KO = ["F", "SF", "QF", "R16", "R32", "R64", "R128"]; main, qual = [], []
    for size, b, h in templates(txt):
        (qual if re.search("qualif", h, re.I) else main).append((size, bracket(size, b)))
    md, qd = {}, {}
    if main:
        fin = [x for x in main if x[0] in (2, 4, 8)][:1] if len(main) > 1 else []; secs = [x for x in main if x not in fin]
        if secs:
            top = [r[0] for r in secs[0][1]]; k = len(secs)                       # k sections: the last round of each is a round of k matches
            base = {1: 0, 2: 1, 4: 2, 8: 3}.get(k)
            if base is not None and len({x[0] for x in secs}) == 1:
                rounds = len(secs[0][1])
                for i in range(rounds): md[KO[base + rounds - 1 - i]] = [m for s in secs for m in s[1][i]]
        for s, rs in fin:
            for i, r in enumerate(rs): md.setdefault(KO[len(rs) - 1 - i], r)
    if qual:
        n = max(len(x[1]) for x in qual)
        for i in range(n): qd[f"Q{i + 1}"] = [m for x in qual if len(x[1]) > i for m in x[1][i]]
    od = ["R128", "R64", "R32", "R16", "QF", "SF", "F"]
    return {r: md[r] for r in od if r in md}, qd


def wiki(ev, N):
    y, g = ev["a"][:4], "Men" if ev["t"] == "a" else "Women"; seen = []
    for q in (ev["n"], ev["city"]):
        q = re.sub(r"\b(ATP|WTA|Masters 1000|presented by.*|powered by.*)\b", "", q)
        r = get("https://en.wikipedia.org/w/api.php", action="query", list="search", srsearch=f'intitle:"{y}" intitle:singles {q}', srlimit=20, format="json")
        for x in r["query"]["search"]:
            t = x["title"]
            if t.startswith(y) and re.search(rf"– ({g}'s singles|Singles)$", t, re.I) and set(plain(q).split()) & (set(plain(t).split()) - {"open", "international", "singles", "mens", "womens", "tennis"}): seen.append(t)
    for t in dict.fromkeys(seen):
        md, qd = draws(get("https://en.wikipedia.org/w/api.php", action="parse", page=t, prop="wikitext", format="json", formatversion=2)["parse"]["wikitext"])
        who = {x[0] for d in (md, qd) for r in d.values() for m in r for x in (m or []) if x}
        if who and (md or qd) and sum(N.find(ev["t"], n) is not None for n in who) >= 0.4 * len(who): return md, qd, t      # not the men's event of the same town
    return None


def fullname(t, s, N, also):
    """the draw sheets cut long names: "Al… Davidovich Fokina" -> Alejandro Davidovich Fokina"""
    if "…" not in s[0] and "..." not in s[0]: return s
    a, _, b = s[0].replace("...", "…").partition("…"); a, b = plain(a), plain(b); fit = lambda n: plain(n).startswith(a) and plain(n).endswith(" " + b)
    c = [n for n in also if fit(n)] or [p[1] for p in sorted((p for p in N.n.values() if p[0][0] == t and fit(p[1]) and (not s[1] or not p[2] or p[2] == s[1])), key=lambda p: p[3] or 9999)]
    return ((c[0] if c else " ".join(x for x in (s[0].split("…")[0].split(" ")[0], s[0].split("…")[1].strip()) if x)),) + tuple(s[1:])


def sheets(e, w, N):
    """the tours' draw sheets (state/pdf, watch.py) and the Wikipedia draw as one: a match has the result of the one that knows it"""
    f = os.path.join(ST, "pdf", e["id"] + ".json"); P = json.load(open(f)) if os.path.exists(f) else {}; out = []; also = {x[0] for d in (w or ())[:2] for L in d.values() for m in L for x in m if x}
    for k, wk in (("m", w[0] if w else {}), ("q", w[1] if w else {})):
        r = (P.get(k) or {}).get("r")
        if not r: out.append(wk); continue
        r = {q: [tuple(fullname(e["t"], tuple(x), N, also) if isinstance(x, list) else x for x in m) for m in L] for q, L in r.items()}
        for q, L in r.items():
            o = wk.get(q) or []
            if len(o) != len(L): continue
            for i, (x, y) in enumerate(L):
                full = isinstance(x, tuple) and isinstance(y, tuple); u, v = o[i]
                if u and v and (not full or not (x[3] or y[3])) and all(not isinstance(p, tuple) or {N.find(e["t"], p[0]) or plain(p[0])} & {N.find(e["t"], z[0]) or plain(z[0]) for z in (u, v)} for p in (x, y)): L[i] = (u, v)
        out.append(r)
    return (*out, (w[2] if w else "") + (" + sheets" if P else "")) if any(out) else None


bare = lambda d: {r: [tuple(None if isinstance(x, str) else x for x in m) for m in L] for r, L in d.items()}


def score(x, y):
    """two sides of a bracket match -> (0 or 1 = who won, None = not played; sets from the winner's side; retired)"""
    won = 0 if x[3] and not y[3] else 1 if y[3] and not x[3] else None
    if won is None: return None, [], False
    w, l = (y, x) if won else (x, y); S = [(p, q) for p, q in zip(w[4], l[4]) if p != "wo" and q != "wo"]
    return won, [(p[0], q[0], min(p[1] or 0, q[1] or 0) if p[1] is not None or q[1] is not None else None) for p, q in S], any(p[2] or q[2] for p, q in S)


def overlay(e, md, qd, N):
    """put a draw into an event page: matches already known keep their box score and odds"""
    t = e["t"]; at = {frozenset(m[:2]): i for i, m in enumerate(e["m"])}; pl = e["pl"]

    def pid(s):
        i = N.find(t, s[0]) or next((k for k, v in pl.items() if plain(v[0]) == plain(s[0])), None) or t + "x" + plain(s[0]).replace(" ", "")
        q = pl.setdefault(i, [N.n[i][1] if i in N.n else s[0], s[1] or (N.n[i][2] if i in N.n else None), None, 1 if i in N.n else 0])
        if s[2]: q[2] = s[2]
        return i

    def conv(dr):
        out = []; part = {}
        for r, L in dr.items():
            row = []
            for x, y in L:
                if not x or not y or isinstance(x, str) or isinstance(y, str):
                    z = [pid(q) if q and not isinstance(q, str) else None for q in (x, y)]      # one side is known: he, and Bye or Qualifier
                    if any(z): part.setdefault(r, {})[len(row)] = [z[0] or 0, z[1] or 0, next((q for q in (x, y) if isinstance(q, str)), "")]
                    row.append(None); continue
                a, b = pid(x), pid(y); k = frozenset((a, b)); won, S, ret = score(x, y)
                if k not in at:
                    sc = "" if won is None else (" ".join(f"{p}-{q}" + (f"({z})" if z is not None else "") for p, q, z in S) or "W/O") + (" ret." if ret else "")
                    e["m"].append([b, a, r, sc, None, None, None, None] if won == 1 else [a, b, r, sc, None, None, None, None]); at[k] = len(e["m"]) - 1
                row.append(at[k])
            out.append([r, row])
        while out and all(i is None for i in out[-1][1]) and out[-1][0] not in part: out.pop()
        return out, part
    # a page somebody has started with a few seeds is not a draw yet
    known = lambda d: len({x[0] for L in d.values() for m in L for x in m if x and not isinstance(x, str)}) >= len(next(iter(d.values()))) / 2
    md = md if md and known(md) else {}; qd = qd if qd and known(qd) else {}
    if md: e["md"], e["mp"] = conv(md); e["dr"] = 2 * len(next(iter(md.values())))
    if qd: e["qd"], e["qp"] = conv(qd)
    return e


# ---------- ESPN: who plays today and tomorrow ----------
def espn(day): return [get(f"https://site.api.espn.com/apis/site/v2/sports/tennis/{t}/scoreboard", dates=day.strftime("%Y%m%d"), limit=300) for t in ("atp", "wta")]


def schedule(boards, days, N):
    out = {}
    for d in boards:
        for e in d.get("events", []):
            for g in e.get("groupings", []):
                k = {"Men's Singles": "a", "Women's Singles": "w"}.get(g["grouping"]["displayName"])
                if not k: continue
                rn = collections.Counter(c["round"]["displayName"] for c in g["competitions"]); rd = lambda r: {"Final": "F", "Semifinal": "SF", "Quarterfinal": "QF", "Qualifying 1st Round": "Q1", "Qualifying 2nd Round": "Q2", "Qualifying Final": "Q3" if rn["Qualifying 2nd Round"] else "Q2", "Round Robin": "RR"}.get(r) or ({8: "R16", 16: "R32", 32: "R64", 64: "R128"}.get(rn[r], r) if r.startswith("Round ") else r)
                for c in g["competitions"]:
                    P = [x["athlete"]["displayName"] for x in c["competitors"]]
                    if c["date"][:10] not in days or len(P) != 2 or "TBD" in P or c["status"]["type"].get("completed"): continue
                    a, b = (N.find(k, x) for x in P)
                    out[(k, frozenset(P))] = dict(t=k, utc=c["date"][:16] + "Z", day=c["date"][:10], tv=c.get("timeValid", True), r=rd(c["round"]["displayName"]), an=P[0], bn=P[1], a=a, b=b, evn=e["name"], city=(e.get("venue") or {}).get("displayName", ""))
    return list(out.values())


# ---------- prices ----------
BOOKS = ("pinnacle", "williamhill", "betfair_ex_eu", "unibet_eu", "unibet", "betsson", "marathonbet", "onexbet", "nordicbet")


def odds_api(key):
    """up to three big bookmakers per match: winner, main total of games, main handicap"""
    B = "https://api.the-odds-api.com/v4/sports"; out = []
    for s in get(B, apiKey=key):
        if s["key"].startswith("tennis_"): out += odds_rows(get(f"{B}/{s['key']}/odds", apiKey=key, regions="eu", markets="h2h,totals,spreads"), "a" if "_atp_" in s["key"] else "w")
    return out


def odds_rows(events, t):
    out = []; even = lambda L: min(L, key=lambda z: abs(z[1] - z[2])) if L else None
    for e in events:
        A, H = e["home_team"], e["away_team"]; bk = []
        for b in sorted(e["bookmakers"], key=lambda b: BOOKS.index(b["key"]) if b["key"] in BOOKS else 99):
            m = {x["key"]: x["outcomes"] for x in b["markets"]}; h = {o["name"]: o["price"] for o in m.get("h2h", [])}
            if A not in h or H not in h: continue
            tt, sp = collections.defaultdict(dict), collections.defaultdict(dict)
            for o in m.get("totals", []): tt[o["point"]][o["name"][0]] = o["price"]
            for o in m.get("spreads", []): sp[o["point"] if o["name"] == A else -o["point"]]["a" if o["name"] == A else "b"] = o["price"]
            to = even([(k, v["O"], v["U"]) for k, v in tt.items() if len(v) == 2]); hc = even([(k, v["a"], v["b"]) for k, v in sp.items() if len(v) == 2])
            bk.append(dict(k=b["key"], n=b["title"], h2h=[h[A], h[H]], tot=to and dict(line=to[0], o=to[1], u=to[2]), hc=hc and dict(line=hc[0], a=hc[1], b=hc[2])))
            if len(bk) == 3: break
        if bk: out.append((t, A, H, bk[0]["h2h"][0], bk[0]["h2h"][1], e["commence_time"][:16] + "Z", bk))
    return out


def book_moves(rec, a, bk, x):
    """each price next to the first one seen for it; x = the listed first player is player a of the row"""
    op = rec.setdefault("bk", {}); out = []
    for b in bk:
        b = b if x else turn(b); o = op.setdefault(b["k"], {}); h = b["h2h"]; f = o.setdefault("h", dict(zip((a[0], a[1]), h))); q = dict(n=b["n"], h2h=[[f[a[0]], h[0]], [f[a[1]], h[1]]])
        s = a[0] < a[1]                                             # first prices are kept from the side of the player whose id sorts first
        for k, c in (("tot", "t"), ("ts", "ts")):
            z = b.get(k)
            if z: f = o.setdefault(f"{c}{z['line']}", [z["o"], z["u"]]); q[k] = dict(line=z["line"], o=[f[0], z["o"]], u=[f[1], z["u"]])
        for k, c in (("hc", "s"), ("sh", "sh")):
            z = b.get(k)
            if z: f = o.setdefault(f"{c}{z['line'] if s else 0 - z['line']}", [z["a"], z["b"]] if s else [z["b"], z["a"]]); f = f if s else f[::-1]; q[k] = dict(line=z["line"], a=[f[0], z["a"]], b=[f[1], z["b"]])
        if b.get("cs"): q["cs"] = {k: [o.setdefault("c" + (k if s else k[::-1]), v), v] for k, v in b["cs"].items()}
        out.append(q)
    return out


def kalshi_rows(markets, t):
    ev = collections.defaultdict(list); out = []
    for m in markets: ev[m["event_ticker"]].append(m)
    MON = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
    for k, L in ev.items():
        if len(L) != 2: continue
        P = []
        for m in L:
            b, a, l = (float(m.get(x) or 0) for x in ("yes_bid_dollars", "yes_ask_dollars", "last_price_dollars")); P.append((a + b) / 2 if 0 < b < a < 1 and a - b <= .12 else l)
        if not all(0.01 < p < .99 for p in P): continue
        d = re.search(r"-(\d\d)([A-Z]{3})(\d\d)", k); s = sum(P)
        out.append((t, L[0]["yes_sub_title"], L[1]["yes_sub_title"], round(s / P[0], 2), round(s / P[1], 2), f"20{d.group(1)}-{MON[d.group(2)]:02d}-{d.group(3)}" if d else None))
    return out


def kalshi():
    out = []
    for s, t in (("KXATPMATCH", "a"), ("KXWTAMATCH", "w"), ("KXATPCHALLENGERMATCH", "a"), ("KXWTACHALLENGERMATCH", "w"), ("KXUNITEDCUPMATCH", None)):
        cur, L = "", []
        for _ in range(10):
            d = safe(get, "https://api.elections.kalshi.com/trade-api/v2/markets", series_ticker=s, status="open", limit=1000, **({"cursor": cur} if cur else {})) or {}
            L += d.get("markets", []); cur = d.get("cursor")
            if not cur: break
        out += kalshi_rows(L, t)
    return out


def prices_of(key, N):
    """Unibet and Bovada first, then up to three from The Odds API; Kalshi only for a match none of them has"""
    last = lambda n: plain(n).split(" ")[-1]; out = {}
    for L in (safe(unibet, get, safe), safe(bovada, get, safe), safe(odds_api, key) if key else None, safe(kalshi)):
        print("  prices", len(L or []))
        for r in L or []:
            t = r[0] or next((g for g in "aw" if N.find(g, r[1]) and N.find(g, r[2])), None); k = (t, frozenset((last(r[1]), last(r[2])))); bk = r[6] if len(r) > 6 else []
            if not t: continue
            if k not in out: out[k] = [t, *r[1:6], list(bk)]
            elif bk and out[k][6]:
                x = last(r[1]) == last(out[k][1]); have = {b["n"].split(" ")[0] for b in out[k][6]}; out[k][6] += [b if x else turn(b) for b in bk if b["n"].split(" ")[0] not in have]
    return [tuple(r) for r in out.values()]


def book_side(rec, a):
    """the stored prices of a match, seen from player a"""
    if rec["who"] == a: return rec["books"]
    f = lambda z: dict(line=0 - z["line"], a=z["b"], b=z["a"])
    return [{**b, "h2h": b["h2h"][::-1], **{k: f(b[k]) for k in ("hc", "sh") if k in b}, **({"cs": {k[::-1]: v for k, v in b["cs"].items()}} if "cs" in b else {})} for b in rec["books"]]


def merge(sched, prices, state, N, now, active):
    """schedule + prices -> the rows of data/live.json; the first price seen for a match stays as its opening price"""
    ids = lambda t, x: N.find(t, x) or t + "x" + plain(x).replace(" ", ""); rows = {}
    where = collections.defaultdict(list)                                       # player -> running events he is in
    for e in active:
        for p in e["pl"]: where[p].append(e)

    def event(t, a, b, evn="", city=""):
        for e in where.get(a, []):
            if e in where.get(b, []): return e
        w = set(plain(evn).split()) - {"open", "international", "tennis"}
        for e in active:
            if e["t"] == t and (plain(e["city"]) and plain(e["city"]) in plain(city) or w & (set(plain(e["n"]).split()) - {"open", "international", "tennis"})): return e
    cls = lambda e, t: "ch" if e and e["lv"] == "CH" else "125" if e and e["lv"] == "125" else "atp" if t == "a" else "wta"
    for s in sched:
        a, b = s["a"] or ids(s["t"], s["an"]), s["b"] or ids(s["t"], s["bn"]); e = event(s["t"], a, b, s["evn"], s["city"])
        rows[(frozenset((a, b)))] = dict(a=a, b=b, an=s["an"], bn=s["bn"], day=s["day"], utc=s["utc"] if s["tv"] else None, r=s["r"], ev=e and e["id"], evn=e["n"] if e else s["evn"], tour=cls(e, s["t"]))
    for t, x, y, p, q, when, *bk in prices:
        if not p or not q: continue
        a, b = ids(t, x), ids(t, y); k = frozenset((a, b)); day = (when or now.date().isoformat())[:10]; sk = "|".join(sorted(k)) + "|"
        old = next((z for z in state if z.startswith(sk) and abs((dt.date.fromisoformat(z[-10:]) - dt.date.fromisoformat(day)).days) <= 3), None)
        rec = state.setdefault(old or sk + day, dict(open={a: p, b: q}, at=now.strftime("%Y-%m-%dT%H:%MZ"))); rec["cur"] = {a: p, b: q}
        if k not in rows:
            if now.date().isoformat() <= day <= (now.date() + dt.timedelta(1)).isoformat():
                e = event(t, a, b); rows[k] = dict(a=a, b=b, an=x, bn=y, day=day, utc=when if when and "T" in when else None, r=None, ev=e and e["id"], evn=e["n"] if e else "", tour=cls(e, t))
        z = rows.get(k)
        if bk and bk[0]:
            rec["who"] = a; rec["books"] = book_moves(rec, (a, b), bk[0], True); f = rec["books"][0]["h2h"]; rec["open"] = {a: f[0][0], b: f[1][0]}
        if not z: continue
        z["open"] = [rec["open"][z["a"]], rec["open"][z["b"]]]; z["cur"] = [rec["cur"][z["a"]], rec["cur"][z["b"]]]
        if rec.get("books"): z["books"] = book_side(rec, z["a"])
    # played matches: only the first and the last price stay, for a history of our own
    f = os.path.join(ST, "odds_log.json"); log = json.load(open(f)) if os.path.exists(f) else {}
    for z in [z for z in state if (now.date() - dt.date.fromisoformat(z[-10:])).days > 3]: v = state.pop(z); log[z] = [v["open"], v["cur"]]
    json.dump(log, open(f, "w"), separators=(",", ":"), sort_keys=True)
    for z in rows.values():
        e = next((e for e in active if e["id"] == z["ev"]), None); z["ac"], z["bc"] = (N.n[i][2] if i in N.n else None for i in (z["a"], z["b"]))
        z["s"], z["lv"] = (e["s"], e["lv"]) if e else ("H", "250"); z["h2h"] = meetings(z["a"], z["b"])
    return sorted(rows.values(), key=lambda z: (z["day"], z["utc"] or "9", z["evn"]))


def meetings(a, b):
    try: m = [z[11] for z in R(f"p/{a}.json")["m"] if z[7] == b]; return [sum(m), len(m) - sum(m)]
    except OSError: return [0, 0]


def running(now):
    """events of the calendar on now, in qualifying or about to start (main draw within four days, eight for a Grand Slam; qualifying is played before it): page made from last season's edition when the results files do not have it yet"""
    ev = {e[0]: e for e in R("events.json")}; out = []; lo, hi = now.date().isoformat(), (now.date() + dt.timedelta(4)).isoformat(); hs = (now.date() + dt.timedelta(8)).isoformat()
    for n in R("next.json"):
        if not (n[4] <= (hs if n[2] == "Grand Slam" else hi) and n[5] >= lo) or not n[7]: continue
        old = R(f"e/{n[7]}.json"); y = int(n[5][:4]); k = f"{n[7][0]}{y}-{n[7].split('-', 1)[1]}"
        if k in ev: e = R(f"e/{k}.json")
        else: e = {**old, "id": k, "y": y, "n": n[0], "a": n[4], "b": n[5], "pl": {}, "m": [], "md": [], "qd": [], "rr": [], "sp": None, "spl": None, "pm": 0, "s": n[3]}
        out.append(e)
    for k, e in ev.items():
        if e[6] <= hi and e[7] >= lo and not any(x["id"] == k for x in out): out.append(R(f"e/{k}.json"))
    return out


def main():
    now = dt.datetime.now(dt.timezone.utc); N = Names(R("players.json")); act = running(now); ev = R("events.json"); have = {e[0] for e in ev}
    print("running or next", [e["id"] for e in act])
    # what is on now, with its draw: build.py takes the finished matches from here (and from state/res.json) until the archives have them
    rd_ = os.path.join(ST, "run"); os.makedirs(rd_, exist_ok=True)
    for f in os.listdir(rd_):
        if json.load(open(os.path.join(rd_, f)))["b"] < (now.date() - dt.timedelta(40)).isoformat(): os.remove(os.path.join(rd_, f))
    for e in act:
        w = None if e["lv"] == "Team" else safe(wiki, e, N); w = None if e["lv"] == "Team" else safe(sheets, e, w, N) or w; f = os.path.join(rd_, e["id"] + ".json"); old = json.load(open(f)) if os.path.exists(f) else {}
        json.dump({**{k: e.get(k) for k in ("n", "t", "y", "lv", "s", "a", "b", "city", "dr")}, "draw": [bare(x) for x in w[:2]] if w else old.get("draw")}, open(f, "w"), separators=(",", ":"), ensure_ascii=False)
        if e["lv"] == "Team": continue
        if w: overlay(e, w[0], w[1], N); print("  draw", e["id"], w[2], {r: len(x) for r, x in w[0].items()})
        W(f"e/{e['id']}.json", e)
        if e["id"] not in have: ev.append([e["id"], e["n"], e["t"], e["y"], e["lv"], e["s"], e["a"], e["b"], e["city"], e["c2"], e["alt"], None, None, e["dr"], None, None])
    # finished women's events of the season: keep their draw pages, build.py completes the results feed with them
    os.makedirs(os.path.join(ST, "draws"), exist_ok=True); todo = [e for e in ev if e[2] == "w" and e[6] > R("meta.json")["wtaBox"] and e[7] < now.date().isoformat() and e[4] not in ("Finals", "Team")]
    fails = 0; random.shuffle(todo)
    for x in [x for x in todo if not os.path.exists(os.path.join(ST, "draws", x[0] + ".json"))][:20]:       # a few each run
        if fails > 3: break
        f = os.path.join(ST, "draws", x[0] + ".json")
        if os.path.exists(f): continue
        e = R(f"e/{x[0]}.json"); w = safe(wiki, e, N); fails = 0 if w else fails + 1
        if w and any(m and m[0] and m[0][3] or m and m[1] and m[1][3] for m in w[0].get("F", [])): json.dump(w, open(f, "w"), separators=(",", ":"), ensure_ascii=False)
    W("events.json", sorted(ev, key=lambda e: (e[6], e[0])))
    days = [now.date() + dt.timedelta(i) for i in (0, 1)]; boards = [b for d in days for b in (safe(espn, d) or [])]
    sched = schedule(boards, {d.isoformat() for d in days}, N); key = os.environ.get("ODDS_API_KEY") if now.hour in (1, 2, 10, 11, 19, 20) and re.search(r"T\d\d$", os.environ.get("DUE", "")) else None; prices = prices_of(key, N)
    os.makedirs(ST, exist_ok=True); sp = os.path.join(ST, "odds.json"); state = json.load(open(sp)) if os.path.exists(sp) else {}
    rows = merge(sched, prices, state, N, now, act); json.dump(state, open(sp, "w"), separators=(",", ":"), sort_keys=True, ensure_ascii=False)
    first = {}
    for z in rows:
        if z["ev"] and z["utc"]: first[z["ev"]] = min(first.get(z["ev"], "9"), z["utc"])
    json.dump(dict(at=now.strftime("%Y-%m-%dT%H:%MZ"), first=first), open(os.path.join(ST, "first.json"), "w"))
    W("live.json", dict(at=now.strftime("%Y-%m-%dT%H:%MZ"), matches=rows)); print("matches", len(rows), "with prices", sum("cur" in z for z in rows))


if __name__ == "__main__": main()
