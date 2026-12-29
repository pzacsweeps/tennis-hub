"""Match statistics of the WTA (its own match feed), singles and doubles -> state/wta/<year>.json:
{"ev": {id: [title, start, end, level, surface, city, country]}, "pl": {id: [name, country]}, "m": {"event-match": [S|D, M|Q, round, start "YYYY-MM-DDTHH:MM", minutes, A, A2, B, B2, score, A won 1|0, note, stats|0]}}
A won: the feed writes 2 (3 = B), 4 (5) after a retirement, 7 (8) after a walkover.
stats = [aces, double faults, service points, 1st in, 1st won, 2nd won, service games, break points saved, break points faced] of A, then of B.
python3 scripts/wta.py              events of the last two weeks (every update)
python3 scripts/wta.py 2021 2026    whole seasons, by hand (workflow "Match days"); goes on where it stopped"""
import datetime as dt, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from live import get, safe, ST
W = "https://api.wtatennis.com/tennis/"; O = os.path.join(ST, "wta"); os.makedirs(O, exist_ok=True); today = dt.datetime.now(dt.timezone.utc).date(); END = time.time() + (19800 if len(sys.argv) > 2 else 420)
sec = lambda s: (lambda p: p[0] * 60 + p[1] if len(p) == 3 else None)([int(x) for x in re.findall(r"\d+", s or "")])


def stats(e, y, m):
    L = safe(get, W + f"tournaments/{e}/{y}/matches/{m}/stats"); time.sleep(.25); q = next((x for x in L or [] if x["setnum"] == 0), None)
    if not q or not q["totservplayeda"] or not q["totservplayedb"]: return 0
    g = lambda s, o: [q["aces" + s], q["dblflt" + s], q["totservplayed" + s], q["ptsplayed1stserv" + s], q["ptswon1stserv" + s], q["ptstotwonserv" + s] - q["ptswon1stserv" + s], q["servgamesplayed" + s], q["breakptsplayed" + o] - q["breakptsconv" + o], q["breakptsplayed" + o]]
    return g("a", "b") + g("b", "a")


def season(a, b):
    y = a.year; f = os.path.join(O, f"{b.year}.json"); D = json.load(open(f)) if os.path.exists(f) else dict(ev={}, pl={}, m={}); n = 0; T = []
    for pg in range(5):
        r = get(W + "tournaments/", page=pg, pageSize=100, excludeLevels="ITF", **{"from": a.isoformat(), "to": b.isoformat()})["content"]; T += r
        if len(r) < 100: break
    for t in T:
        i = str(t["tournamentGroup"]["id"]); s = t["startDate"][:10]
        if s > today.isoformat() or t["year"] != b.year: continue
        D["ev"][i] = [t["title"], s, t["endDate"][:10], t.get("level"), t.get("surface"), t.get("city"), t.get("country")]; M = (safe(get, W + f"tournaments/{i}/{b.year}/matches", states="C") or {}).get("matches", []); time.sleep(.3)
        for m in M:
            k = f"{i}-{m['MatchID']}"
            if k in D["m"] or m["DrawMatchType"] not in "SD": continue
            if time.time() > END: json.dump(D, open(f, "w"), separators=(",", ":"), ensure_ascii=False); print("time is up", b.year, i, n); return False
            for z in ("A", "A2", "B", "B2"):
                q = m["PlayerID" + z]
                if q: v = z[1:]; c = z[0]; D["pl"][q] = [f"{m['PlayerNameFirst' + c + v]} {m['PlayerNameLast' + c + v]}".strip(), m["PlayerCountry" + c + v]]
            R = m["ResultString"] or ""; note = "w/o" if re.search(r"w/?o\b|walkover", R, re.I) else "ret" if re.search(r"\bret|def\b", R, re.I) else 0
            D["m"][k] = [m["DrawMatchType"], m["DrawLevelType"], m["RoundID"], (m["MatchTimeStamp"] or "")[:16], sec(m["MatchTimeTotal"]), m["PlayerIDA"], m["PlayerIDA2"], m["PlayerIDB"], m["PlayerIDB2"], m["ScoreString"], int(str(m["Winner"]) in ("2", "4", "7")), note or m["Winner"], 0 if note == "w/o" else stats(i, b.year, m["MatchID"])]; n += 1
        print(b.year, i, t["title"][:40], len(M), "new", n, flush=True)
    json.dump(D, open(f, "w"), separators=(",", ":"), ensure_ascii=False); print("WTA", b.year, "new", n, "all", len(D["m"]), "with stats", sum(bool(x[12]) for x in D["m"].values())); return True


if __name__ == "__main__":
    if len(sys.argv) > 2:
        for y in range(int(sys.argv[2]), int(sys.argv[1]) - 1, -1):
            if not season(dt.date(y, 1, 1), dt.date(y, 12, 31)): break
    else:
        a, b = today - dt.timedelta(14), today + dt.timedelta(2)
        if a.year == b.year: season(a, b)
        else: season(a, dt.date(a.year, 12, 31)); season(dt.date(b.year, 1, 1), b)
