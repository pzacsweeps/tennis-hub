"""First day of qualifying for the tournaments to come and now on: next.json[15], events.json[16] (the dates on the site start there; [4] / [6] stay the start of the main draw, other files refer to it).
Known from qualifying matches on the schedule or played, else the weekday of last season's edition, else what is usual at the level."""
import datetime as dt, json, os
R = lambda f: json.load(open("data/" + f)) if os.path.exists("data/" + f) else None
day = dt.date.fromisoformat; Q = ("Q1", "Q2", "Q3"); NX, EV = R("next.json"), R("events.json"); live = (R("live.json") or {}).get("matches", []); qs = {}; shown = []
for n in NX:
    del n[15:]
    if not n[7] or n[2] == "Team" or "inals" in n[0]: n.append(None); continue
    s = day(n[4]); gs = n[2] == "Grand Slam"; low = n[1] in ("ch", "125"); cap = 7 if gs else 2 if low else 3; k = f"{n[7][0]}{n[5][:4]}-{n[7].split('-', 1)[1]}"
    old = R(f"e/{n[7]}.json") or {}; oq = any(m[2] in Q for m in old.get("m", [])) or bool(old.get("qd")); est = None
    if gs: d = (s.weekday() - day(old["a"]).weekday()) % 7 if old.get("a") else 6; est = s - dt.timedelta(d if d in (5, 6) else 6)
    elif oq:
        d = (s.weekday() - day(old["a"]).weekday()) % 7; est = s - dt.timedelta(d if 0 < d <= cap else 6 if gs else 1 if low else 2) if d or "1000" not in n[2] else None      # a 1000 can be in the calendar with its qualifying
    elif not old.get("m"): est = s - dt.timedelta(6 if gs else 1 if low else 2)
    cur = R(f"e/{k}.json") or {} if k != n[7] else old; first = [m[4] for m in cur.get("m", []) if m[2] == "Q1" and m[4]] + [m["day"] for m in live if m.get("ev") == k and m.get("r") == "Q1"]
    rest = [m["day"] for m in live if m.get("ev") == k and m["day"] < n[4]] + [m[4] for m in cur.get("m", []) if m[2] in Q and m[4]]
    q = min(first) if first else min([*rest, *([est.isoformat()] if est else [])], default=None)
    q = q if q and q < n[4] and (s - day(q)).days <= 9 else None; n.append(q)
    if q: qs[k] = q
    if (s - dt.date.today()).days < 25: shown.append(f"{n[0]} {n[1]} {q}{'' if first else ' (usual)'} > {n[4]}")
for e in EV:
    del e[16:]
    if e[0] in qs and qs[e[0]] < e[6]: e.append(qs[e[0]])
json.dump(NX, open("data/next.json", "w"), separators=(",", ":"), ensure_ascii=False); json.dump(EV, open("data/events.json", "w"), separators=(",", ":"), ensure_ascii=False); print("qualifying from:", *shown, sep="\n  ")
