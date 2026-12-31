"""Matches announced before the live feeds carry them (scripts/fixtures_2027.txt) -> added to data/live.json. "+" after the time means: follows the match before it."""
import datetime as dt, json, os, sys
sys.path.insert(0, "scripts"); from live import Names, book_side
today = sys.argv[1]; pl = json.load(open("data/players.json")); N = Names(pl); by = {p[0]: p for p in pl}; f = "data/live.json"
live = json.load(open(f)) if os.path.exists(f) else dict(at="", matches=[]); have = {frozenset((m["a"], m["b"])) for m in live["matches"]}; miss = []


def h2h(a, b):
    try: m = [z[11] for z in json.load(open(f"data/p/{a}.json"))["m"] if z[7] == b]; return [sum(m), len(m) - sum(m)]
    except OSError: return [0, 0]


for i, x in enumerate(open("scripts/fixtures_2027.txt", encoding="utf-8").read().split("\n")):
    if not x: continue
    u, an, bn, note, t = x.split("|"); a, b = N.find(t, an), N.find(t, bn)
    if not a: miss.append(an)
    if not b: miss.append(bn)
    if u[:10] < today or not a or not b: continue
    old = next((m for m in live["matches"] if {m["a"], m["b"]} == {a, b} and abs((dt.date.fromisoformat(m["day"]) - dt.date.fromisoformat(u[:10])).days) <= 1), None)
    if old:                                     # already there: from a bookmaker (no tournament, no round, a rough time) or from the schedule
        if not old.get("ev"): old.update(day=u[:10], utc=u.replace("+", "Z"), after=u.endswith("+"))
        old.update(r=old.get("r") or "RR", note=note, ev=t + "2027-9900", evn="United Cup", lv="Team", s="H", tour="atp" if t == "a" else "wta"); continue
    if frozenset((a, b)) in have: continue
    live["matches"].append(dict(a=a, b=b, an=by[a][1], bn=by[b][1], ac=by[a][2], bc=by[b][2], day=u[:10], utc=u.replace("+", "Z"), after=u.endswith("+"), r="RR", note=note, ev=t + "2027-9900", evn="United Cup", lv="Team", s="H", tour="atp" if t == "a" else "wta", h2h=h2h(a, b), o=i))
# prices already seen for these matches (state/odds.json, written by live.py)
S = json.load(open("state/odds.json")) if os.path.exists("state/odds.json") else {}
for m in live["matches"]:
    z = next((v for k, v in S.items() if k.startswith("|".join(sorted((m["a"], m["b"]))) + "|") and abs((dt.date.fromisoformat(k[-10:]) - dt.date.fromisoformat(m["day"])).days) <= 3), None)
    if z and "cur" not in m: m["open"], m["cur"] = [z["open"][m["a"]], z["open"][m["b"]]], [z["cur"][m["a"]], z["cur"][m["b"]]]
    if z and z.get("books") and "books" not in m: m["books"] = book_side(z, m["a"])
json.dump(live, open(f, "w"), separators=(",", ":"), ensure_ascii=False); print("fixtures", len(live["matches"]), "not found", miss)
