"""Runs last: the doubles of today and the next two days (ESPN) with prices (Unibet) -> "doubles" in data/live.json. The first price of a match stays in state/odds_d.json."""
import collections, datetime as dt, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from live import R, W, ST, get, safe, plain
now = dt.datetime.now(dt.timezone.utc); PL = R("players.json"); full, short = collections.defaultdict(list), collections.defaultdict(list)
for p in PL: w = plain(p[1]).split() or ["x"]; full[(p[0][0], " ".join(sorted(w)))].append(p); short[(p[0][0], w[0][0] + w[-1])].append(p)


def who(t, n, cc):
    w = plain(n).split() or ["x"]; L = full.get((t, " ".join(sorted(w)))) or [p for p in short.get((t, w[0][0] + w[-1]), []) if p[2] == cc]
    return [L[0][0], L[0][1], L[0][2] or cc] if len(L) == 1 else ["~" + f"{t}d-" + re.sub(r"[^a-z]+", "-", plain(n)).strip("-"), n, cc]


NX = safe(R, "next.json") or []; NX = [[f"{z[1][0]}{z[5][:4]}-{z[7].split('-', 1)[1]}", z[0], z[1][0], int(z[4][:4]), z[2], z[3], z[4], z[5], z[6]] for z in NX if z[7]]
EV = [e for e in R("events.json") + NX if e[6] <= (now.date() + dt.timedelta(3)).isoformat() and e[7] >= (now.date() - dt.timedelta(2)).isoformat()]; GEN = {"open", "international", "tennis", "the", "championships", "presented", "by", "cup"}
def event(t, name, city):
    c, n = plain(city.split(",")[0]), set(plain(name).split()) - GEN; L = [e for e in EV if e[2] == t and e[4] not in ("CH", "125")]
    for f in (lambda e: c and c in plain(f"{e[8]} {e[1]}"), lambda e: n & (set(plain(f"{e[1]} {e[8]}").split()) - GEN)):
        x = [e for e in L if f(e)]
        if x: return x[0]


rows = {}
for i in range(3):
    for tour in ("atp", "wta"):
        for e in (safe(get, f"https://site.api.espn.com/apis/site/v2/sports/tennis/{tour}/scoreboard", dates=(now.date() + dt.timedelta(i)).strftime("%Y%m%d"), limit=300) or {}).get("events", []):
            for g in e.get("groupings", []):
                t = {"mens-doubles": "a", "womens-doubles": "w"}.get(g["grouping"]["slug"])
                if not t: continue
                for c in g["competitions"]:
                    if c["status"]["type"].get("completed") or not now.date().isoformat() <= c["date"][:10] <= (now.date() + dt.timedelta(2)).isoformat(): continue
                    T = [[who(t, a["displayName"], (a.get("flag") or {}).get("href", "").split("/")[-1][:-4].upper()) for a in (x.get("roster") or {}).get("athletes", [])] for x in c["competitors"]]
                    if [len(x) for x in T] != [2, 2] or any("tbd" in plain(p[1]) for x in T for p in x): continue
                    v = event(t, e["name"], (e.get("venue") or {}).get("displayName", "")); r = (c.get("round") or {}).get("displayName", "")
                    rows[c["id"]] = dict(ev=v and v[0], evn=v[1] if v else e["name"], s=v[5] if v else "H", lv=v[4] if v else "250", t=t, day=c["date"][:10], utc=c["date"][:16] + "Z" if c.get("timeValid", True) else None, r={"Final": "F", "Semifinal": "SF", "Quarterfinal": "QF"}.get(r, r.replace("Round ", "R")), a=T[0], b=T[1])
        time.sleep(.3)
f = os.path.join(ST, "odds_d.json"); S = json.load(open(f)) if os.path.exists(f) else {}; B = "https://eu1.offering-api.kambicdn.com/offering/v2018/ub/"; n = 0
L = [e for e in (safe(get, B + "listView/tennis.json", client_id=2, channel_id=1, useCombined="true", lang="en_GB", market="GB") or {}).get("events", [])] if rows else []
last = lambda s: frozenset(plain(x).split()[-1] for x in re.split(r"\s*/\s*", s or "") if plain(x))
for e in L:
    v = e["event"]; h, a = last(v.get("homeName")), last(v.get("awayName")); o = next((b["outcomes"] for b in e.get("betOffers", []) if b["criterion"]["englishLabel"] == "Match Odds"), [])
    if len(h) != 2 or len(a) != 2 or len(o) != 2: continue
    q = {x["type"]: round(x["odds"] / 1000, 2) for x in o if x.get("odds")}
    if len(q) != 2: continue
    for k, m in rows.items():
        x, y = (frozenset(plain(p[1]).split()[-1] for p in m[z]) for z in "ab")
        if {x, y} == {h, a}: p = [q["OT_ONE"], q["OT_TWO"]] if x == h else [q["OT_TWO"], q["OT_ONE"]]; z = S.setdefault(k, p); m["o"] = [*z, *p]; n += 1
json.dump({k: v for k, v in S.items() if k in rows}, open(f, "w"), separators=(",", ":"))
D = R("live.json"); D["doubles"] = sorted(rows.values(), key=lambda m: (m["day"], m["utc"] or "9")); W("live.json", D); print("doubles to come", len(rows), "with prices", n)
