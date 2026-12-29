"""The day (UTC, with the hour) of every singles match on ESPN -> state/days/<year>.json: {"name|name": ["MMDDHH", ...]}.
python3 scripts/days.py            the last ten days (every update)
python3 scripts/days.py 2008 2026  whole seasons, by hand (workflow "Match days")"""
import datetime as dt, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from live import get, safe, plain, ST
D = os.path.join(ST, "days"); os.makedirs(D, exist_ok=True); today = dt.datetime.now(dt.timezone.utc).date(); Y = {}
path = lambda y: os.path.join(D, f"{y}.json"); year = lambda y: Y.setdefault(y, json.load(open(path(y))) if os.path.exists(path(y)) else {})


def read(day):
    n = 0
    for t in ("atp", "wta"):
        for e in (safe(get, f"https://site.api.espn.com/apis/site/v2/sports/tennis/{t}/scoreboard", dates=day.strftime("%Y%m%d"), limit=300) or {}).get("events", []):
            for g in e.get("groupings", []):
                if g["grouping"]["slug"] not in ("mens-singles", "womens-singles"): continue
                for c in g["competitions"]:
                    P = sorted(plain((x.get("athlete") or {}).get("displayName")) for x in c["competitors"])
                    if len(P) != 2 or not all(P) or "tbd" in P or not c["status"]["type"].get("completed"): continue
                    d = c["date"]; L = year(d[:4]).setdefault("|".join(P), []); k = d[5:7] + d[8:10] + d[11:13]
                    if k not in L: L.append(k); L.sort(); n += 1
        time.sleep(.3)
    return n


if len(sys.argv) > 2:
    d = dt.date(int(sys.argv[1]), 1, 3); end = min(today, dt.date(int(sys.argv[2]), 12, 31)); y = d.year; n = 0
    while d <= end:
        n += read(d); d += dt.timedelta(5)
        if d.year != y: print(y, n, flush=True); y, n = d.year, 0
    print(y, n)
else: print("match days", sum(read(today - dt.timedelta(i)) for i in (0, 5, 10)))
for y, x in Y.items(): json.dump(x, open(path(y), "w"), separators=(",", ":"), sort_keys=True)
