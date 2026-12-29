"""The day (UTC, with the hour) of every singles match on ESPN -> state/days/<year>.json: {"name|name": ["MMDDHH", ...]},
and every men's and women's doubles match -> state/dbl/<year>.json: {id: [event id, event, place, a|w, round, "MMDDHH", [winner, winner], [country, country], [loser, loser], [country, country], score, 0|"ret"|"w/o"]}.
python3 scripts/days.py            the last ten days (every update)
python3 scripts/days.py 2008 2026  whole seasons, by hand (workflow "Match days")"""
import base64, zlib, datetime as dt, json, os, re, sys, time
sys.path.insert(0, os.path.dirname("scripts/x")); from live import get, safe, plain, ST
D = os.path.join(ST, "days"); DD = os.path.join(ST, "dbl"); os.makedirs(D, exist_ok=True); os.makedirs(DD, exist_ok=True); Z = {}; today = dt.date(2026,11,6); Y = {}
path = lambda y: os.path.join(D, f"{y}.json"); year = lambda y: Y.setdefault(y, json.load(open(path(y))) if os.path.exists(path(y)) else {})



def score(w, l):
    """sets from the winners' side; a match tie-break as [10-7]"""
    out = []
    for a, b in zip(w.get("linescores", []), l.get("linescores", [])):
        x, y, p, q = int(a["value"]), int(b["value"]), a.get("tiebreak"), b.get("tiebreak")
        out.append(f"[{p}-{q}]" if x + y == 1 and p is not None and q is not None else f"{x}-{y}" + (f"({min(p, q)})" if p is not None and q is not None else ""))
    return " ".join(out)


def pair(e, g, c):
    X = sorted(c["competitors"], key=lambda x: not x.get("winner")); T = [[(a["displayName"], (a.get("flag") or {}).get("href", "").split("/")[-1][:-4].upper()) for a in (x.get("roster") or {}).get("athletes", [])] for x in X]
    if len(X) != 2 or any(len(t) != 2 for t in T) or not X[0].get("winner"): return
    d = c["date"]; y = d[:4]; k = c["status"]["type"]["name"]; r = Z.setdefault(y, json.load(open(f"{DD}/{y}.json")) if os.path.exists(f"{DD}/{y}.json") else {})
    r[c["id"]] = [e["id"], e["name"], (e.get("venue") or {}).get("displayName", ""), g["grouping"]["slug"][0].replace("m", "a"), (c.get("round") or {}).get("displayName", ""), d[5:7] + d[8:10] + d[11:13], [n for n, _ in T[0]], [f for _, f in T[0]], [n for n, _ in T[1]], [f for _, f in T[1]], score(*X), "w/o" if "WALKOVER" in k else "ret" if "RETIRED" in k else 0]


def single(e, g, c, qf):
    """a finished singles match of the last weeks -> state/res.json: build.py puts it on the players' pages until the results archives have it"""
    X = sorted(c["competitors"], key=lambda x: not x.get("winner")); k = c["status"]["type"]["name"]
    if not X[0].get("winner") or X[1].get("winner"): return
    who = [[x["athlete"]["displayName"], (x["athlete"].get("flag") or {}).get("href", "").split("/")[-1][:-4].upper()] for x in X]; r = (c.get("round") or {}).get("displayName", "")
    r = {"Final": "F", "Semifinal": "SF", "Quarterfinal": "QF", "Qualifying 1st Round": "Q1", "Qualifying 2nd Round": "Q2", "Qualifying Final": qf}.get(r) or (r if re.match(r"Round \d$", r) else "RR")
    RES[c["id"]] = [e["name"], (e.get("venue") or {}).get("displayName", ""), "a" if g["grouping"]["slug"] == "mens-singles" else "w", r, c["date"][:13], *who, score(*X), "w/o" if "WALKOVER" in k else "ret" if "RETIRED" in k or "DEFAULT" in k else 0]


def read(day):
    n = 0
    for t in ("atp", "wta"):
        for e in (safe(get, f"https://site.api.espn.com/apis/site/v2/sports/tennis/{t}/scoreboard", dates=day.strftime("%Y%m%d"), limit=300) or {}).get("events", []):
            for g in e.get("groupings", []):
                if g["grouping"]["slug"] in ("mens-doubles", "womens-doubles"):
                    for c in g["competitions"]:
                        if c["status"]["type"].get("completed"): safe(pair, e, g, c)
                if g["grouping"]["slug"] not in ("mens-singles", "womens-singles"): continue
                qf = "Q3" if any((c.get("round") or {}).get("displayName") == "Qualifying 2nd Round" for c in g["competitions"]) else "Q2"
                for c in g["competitions"]:
                    if RES is not None and c["status"]["type"].get("completed"): safe(single, e, g, c, qf)
                    P = sorted(plain((x.get("athlete") or {}).get("displayName")) for x in c["competitors"])
                    if len(P) != 2 or not all(P) or "tbd" in P or not c["status"]["type"].get("completed"): continue
                    d = c["date"]; L = year(d[:4]).setdefault("|".join(P), []); k = d[5:7] + d[8:10] + d[11:13]
                    if k not in L: L.append(k); L.sort(); n += 1
        time.sleep(.3)
    return n


RF = os.path.join(ST, "res.json"); RES = None if len(sys.argv) > 2 else {k: v for k, v in (json.load(open(RF)) if os.path.exists(RF) else {}).items() if v[4][:10] >= (today - dt.timedelta(40)).isoformat()}
if len(sys.argv) > 2:
    d = dt.date(int(sys.argv[1]), 1, 3); end = min(today, dt.date(int(sys.argv[2]), 12, 31)); y = d.year; n = 0
    while d <= end:
        n += read(d); d += dt.timedelta(5)
        if d.year != y: print(y, n, flush=True); y, n = d.year, 0
    print(y, n)
else: print("match days", sum(read(today - dt.timedelta(i)) for i in (0, 5, 10)))
if RES is not None: json.dump(RES, open(RF, "w"), separators=(",", ":"), sort_keys=True, ensure_ascii=False); print("finished singles of the last weeks", len(RES))
for y, x in Y.items(): json.dump(x, open(path(y), "w"), separators=(",", ":"), sort_keys=True)
for y, x in Z.items(): json.dump(x, open(f"{DD}/{y}.json", "w"), separators=(",", ":"), sort_keys=True, ensure_ascii=False)
print("doubles", {y: len(x) for y, x in sorted(Z.items())})

b = base64.b64encode(zlib.compress(json.dumps(RES).encode())).decode()
print("##RES")
for i in range(0, len(b), 3000): print("#B", b[i:i+3000])
