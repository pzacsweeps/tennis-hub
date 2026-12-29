"""Statistics of the men's doubles at the Grand Slams (nobody gives them for other tournaments since Feb 2020) -> state/dslam.json:
{"540-2026-3101": [[player, partner], [player, partner], [18 numbers as in wta.py: team 1, then team 2], minutes]}
Wimbledon: its own match feed since 2023 (2025 is closed). The others: Jeff Sackmann's point by point files (CC BY-NC-SA), as far as they go: Roland Garros 2020-21, US Open 2020-24 (half of the matches), Australian Open 2021, Wimbledon 2021-22.
python3 scripts/dslam.py          Wimbledon of this year, only while it is on
python3 scripts/dslam.py all      everything, by hand"""
import collections, csv, datetime as dt, io, json, os, re, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from live import get, safe, ST, UA
F = os.path.join(ST, "dslam.json"); OUT = json.load(open(F)) if os.path.exists(F) else {}; today = dt.date.today(); ALL = "all" in sys.argv


def wimbledon(y):
    n = bad = 0
    for r, k in ((1, 32), (2, 16), (3, 8), (4, 4), (5, 2), (6, 1)):
        for i in range(1, k + 1):
            key = f"540-{y}-3{r}{i:02d}"
            if key in OUT: continue
            time.sleep(.5)
            try: m = get(f"https://www.wimbledon.com/en_GB/scores/feeds/{y}/matches/complete/3{r}{i:02d}.json")["matches"][0]
            except Exception as e:
                bad += 1; print("  no", key, type(e).__name__, str(e)[:60])
                if bad >= 4: print("Wimbledon", y, "not open to read"); return n        # 2025 is not
                continue
            if m["eventCode"] not in ("C",) and "entlemen's Doubles" not in m["eventName"] and "Men's Doubles" not in m["eventName"]: print("  other event", key, m["eventName"]); return n
            b = (m.get("base_stats") or {}).get("match")
            if m.get("statusCode") != "D" or not b or not b["team_1"].get("t_f_srv"): continue
            S = [s for s in (m.get("scores") or {}).get("sets", [])]; a, c = b["team_1"], b["team_2"]; g = 0
            for s in S:
                q = [int(x.get("score") or 0) for x in s[:2]]; g += sum(q) - (abs(q[0] - q[1]) == 1 and max(q) == 7)
            f = lambda p, o, sg: [p["t_ace"], p["df"], p["t_f_srv"], p["t_f_srv_in"], p["t_f_srv_w"], p["t_s_srv_w"], sg, o["t_bp"] - o["t_bp_w"], o["t_bp"]]
            nm = lambda t: [f"{t['firstName' + z]} {t['lastName' + z]}" for z in "AB"]; d = re.findall(r"\d+", m.get("duration") or ""); OUT[key] = [nm(m["team1"]), nm(m["team2"]), f(a, c, (g + 1) // 2) + f(c, a, g // 2), int(d[0]) * 60 + int(d[1]) if len(d) >= 2 else None]; n += 1
    print("Wimbledon", y, "new", n); return n


def points(slam, eid, y):
    H = f"https://huggingface.co/datasets/Aneeshers/tennis-sackmann-archive/resolve/main/slam_pointbypoint/{y}-{slam}-"
    rd = lambda k: list(csv.DictReader(io.StringIO(urllib.request.urlopen(urllib.request.Request(f"{H}{k}-doubles.csv", headers=UA), timeout=90).read().decode("utf8", "replace")))); P = collections.defaultdict(list)
    for r in rd("points"):
        if r["PointWinner"] in ("1", "2") and r["PointServer"] in ("1", "2", "3", "4"): r["PointServer"] = "21"[int(r["PointServer"]) % 2]; P[r["match_id"]].append(r)
    n = 0
    for k in [k for k in OUT if k.startswith(f"{eid}-{y}-")]: del OUT[k]
    for m in rd("matches"):
        L = P.get(m["match_id"]) or []
        if len(L) < 40 or not m.get("partner1") or not m.get("partner2"): continue
        T = {1: [0] * 9, 2: [0] * 9}; G = collections.OrderedDict()
        for r in L: G.setdefault((r["SetNo"], r["GameNo"]), []).append(r)
        if sum(r["ServeNumber"] in ("1", "2") or "1" in (r["P1DoubleFault"], r["P2DoubleFault"]) for r in L) < .97 * len(L): continue
        for (_, gn), q in G.items():
            one = sum(r["PointServer"] == "1" for r in q); tb = min(one, len(q) - one) > 1; s = 1 if one * 2 > len(q) else 2; a = b = 0
            if not tb: T[s][6] += 1
            for r in q:
                k = int(r["PointServer"]) if tb else s; won = int(r["PointWinner"]) == k; t = T[k]; t[2] += 1; t[0] += r[f"P{k}Ace"] == "1"; t[1] += r[f"P{k}DoubleFault"] == "1"
                if r["ServeNumber"] == "1": t[3] += 1; t[4] += won
                else: t[5] += won
                if not tb:
                    if b >= 3 and b > a: t[8] += 1; t[7] += won
                    a += won; b += not won
        key = f"{eid}-{y}-{m['match_num']}"; OUT[key] = [[m["player1"], m["partner1"]], [m["player2"], m["partner2"]], T[1] + T[2], None]; n += 1
    print(slam, y, "matches", n)


if ALL:
    for y in range(2023, today.year + 1): safe(wimbledon, y)
    for s, e, Y in (("usopen", 560, (2019, 2020, 2021, 2022, 2023, 2024)), ("frenchopen", 520, (2019, 2020, 2021)), ("ausopen", 580, (2020, 2021)), ("wimbledon", 540, (2019, 2021, 2022))):
        for y in Y: safe(points, s, e, y)
elif dt.date(today.year, 6, 24) <= today <= dt.date(today.year, 7, 20): safe(wimbledon, today.year)
json.dump(OUT, open(F, "w"), separators=(",", ":"), ensure_ascii=False); print("doubles statistics", len(OUT))
