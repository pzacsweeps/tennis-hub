"""Singles of the United Cup, which ESPN does not have: the tie boxes of the Wikipedia page -> state/res.json (build.py puts them on the pages).
ties(wikitext) -> [(tour, round, date of the box, (name, name), sets from the first one's side, winner 0|1|None, note)]"""
import datetime as dt, json, os, re, sys
MON = {m: i + 1 for i, m in enumerate("January February March April May June July August September October November December".split())}
link = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")


def ties(w):
    out, rnd = [], "RR"; w = re.sub(r"<ref.*?(?:</ref>|/>)|<!--.*?-->", "", w, flags=re.S)
    for m in re.finditer(r"^(=+)\s*(.*?)\s*=+\s*$|\{\{United Cup box.*?(?=\{\{United Cup box|^=|\Z)", w, re.M | re.S):
        if m[1]:
            h = m[2].lower(); rnd = "RR" if "group" in h else "QF" if "quarter" in h else "SF" if "semi" in h else "F" if h.startswith("final") else rnd; continue
        b = m[0]; d = re.search(r"date\s*=\s*(\d+) (\w+) (\d{4})", b); day = f"{d[3]}-{MON[d[2]]:02}-{int(d[1]):02}" if d and d[2] in MON else None
        for t in re.findall(r"\{\{TennisMatch\d?\s*(\|.*?)\}\}\s*(?=\n\s*\||\n?\s*\}\}|$)", b, re.S):
            if "T1P2" in t: continue
            t = re.sub(r"<sup>\(?(\d+)\)?</sup>", r"(\1)", link.sub(lambda q: (q[2] or q[1]).split(" (")[0], t)); S = re.split(r"\|\s*T2P1\s*=", t)
            if len(S) != 2: continue
            A, B = ([x.strip(" '\n") for x in p.split("|")] for p in (re.sub(r"^.*?T1P1\s*=", "", S[0], flags=re.S), S[1])); note = 0; Z = []
            for x, y in zip(A[1:], B[1:]):
                x, y = (re.sub(r"[^\w().]", "", v) for v in (x, y))
                if re.search("w/?o", x + y, re.I): note = "w/o"; won = 1 if re.search("w/?o", x, re.I) else 0
                p, q = (re.match(r"(\d+)(?:\((\d+)\)|\.(\d\d)\d?)?(r?)", v) for v in (x, y))        # 6.035 = six, and three points in the tiebreak
                if p and q:
                    tb = p[2] or p[3] or q[2] or q[3]; Z.append((int(p[1]), int(q[1]), str(int(tb)) if tb else None))
                    if p[4] or q[4]: note = "ret"; won = 1 if p[4] else 0
            if not A[0] or not B[0]: continue
            if not note:
                full = [(a > b) for a, b, _ in Z if max(a, b) >= 7 or max(a, b) >= 6 and abs(a - b) >= 2]; won = 0 if full.count(True) == 2 else 1 if full.count(False) == 2 else None
            out.append((rnd, day, A[0], B[0], Z, won, note))
    return out


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from live import ST, get, plain, safe
    now = dt.datetime.now(dt.timezone.utc).date(); cal = next((x for x in json.load(open(f"{ST}/calendar.json")) if x[0] == f"a{(now + dt.timedelta(5)).year}-9900"), None); fx = {}
    if not cal or not cal[1] <= now.isoformat() <= (dt.date.fromisoformat(cal[2]) + dt.timedelta(2)).isoformat(): sys.exit()
    for x in open("scripts/fixtures_2027.txt", encoding="utf-8").read().split("\n"):
        if x: u, a, b, _, t = x.split("|"); fx[frozenset((plain(a).split()[-1], plain(b).split()[-1]))] = (u[:13], t)
    w = (get("https://en.wikipedia.org/w/api.php", action="parse", page=f"{cal[0][1:5]} United Cup", prop="wikitext", format="json", formatversion=2).get("parse") or {}).get("wikitext") or ""
    f = f"{ST}/res.json"; R = json.load(open(f)) if os.path.exists(f) else {}; n = 0
    for r, day, a, b, Z, won, note in ties(w):
        if won is None: continue
        k = frozenset((plain(a).split()[-1], plain(b).split()[-1])); u, t = fx.get(k, (None, None))
        if not t:                                                     # from the quarterfinals on: the tour of a player who was in the group stage
            t = next((v[1] for q, v in fx.items() if q & k), None)
        if not t: continue
        sc = " ".join(f"{x}-{y}" + (f"({p})" if p else "") for x, y, p in ([(x, y, p) for x, y, p in Z] if won == 0 else [(y, x, p) for x, y, p in Z])); w_, l_ = (a, b) if won == 0 else (b, a)
        R[f"uc{cal[0][1:5]}-{t}-{r}-" + "-".join(sorted(k))] = ["United Cup", "", t, r, u or f"{day}T00", [w_, ""], [l_, ""], sc, note]; n += 1
    json.dump(R, open(f, "w"), separators=(",", ":"), sort_keys=True, ensure_ascii=False); print("United Cup, finished singles", n)
