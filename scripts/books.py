"""Prices of Unibet and Bovada for the next ATP, WTA and Challenger singles: winner, total games, games handicap, total sets, sets handicap, correct score."""
import datetime as dt, re, time
SKIP = re.compile(r"ITF|UTR|doubles|exhibition|futures|specials|juniors|mixed", re.I)
tour = lambda s: "w" if re.search(r"women|wta|ladies", s, re.I) else "a" if re.search(r"\bmen|atp|challenger|gentlemen", s, re.I) else None
even = lambda L: min(L, key=lambda z: abs(z[1] - z[2])) if L else None


def book(k, n, h, tot, hc, ts, sh, cs):
    """h = [A, B]; tot, ts = [(line, over, under)]; hc, sh = [(line of A, A, B)]; cs = {"2-0": price}, A's sets first"""
    T, H, S, Z = even(tot), even(hc), even(ts), next((z for z in sh if abs(z[0]) == 1.5 and z[0] == (-1.5 if h[0] <= h[1] else 1.5)), even(sh))
    ou = lambda z: z and dict(line=z[0], o=z[1], u=z[2]); ab = lambda z: z and dict(line=z[0], a=z[1], b=z[2])
    return dict(k=k, n=n, h2h=h, tot=ou(T), hc=ab(H), ts=ou(S), sh=ab(Z), cs=cs or None)


def unibet(get, safe, days=6):
    B = "https://eu1.offering-api.kambicdn.com/offering/v2018/ub/"; q = dict(lang="en_GB", market="GB"); out = []; lim = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days)).strftime("%Y-%m-%dT%H:%MZ")
    for e in get(B + "listView/tennis.json", client_id=2, channel_id=1, useCombined="true", **q)["events"]:
        e = e["event"]; path = " / ".join(p["englishName"] for p in e["path"]); A, H = e.get("homeName"), e.get("awayName")
        if e["state"] != "NOT_STARTED" or SKIP.search(path) or not A or not H or "/" in A + H or e["start"] > lim: continue
        d = safe(get, B + f"betoffer/event/{e['id']}.json", **q); time.sleep(.3); h, tot, hc, ts, sh, cs = None, [], [], [], [], {}
        for b in (d or {}).get("betOffers", []):
            l = b["criterion"]["englishLabel"]; o = {x["type"]: x for x in b["outcomes"] if x.get("odds") and x.get("status") == "OPEN"}; p = lambda k: round(o[k]["odds"] / 1000, 2)
            if l == "Match Odds" and {"OT_ONE", "OT_TWO"} <= o.keys(): h = [p("OT_ONE"), p("OT_TWO")]
            elif l in ("Total Games", "Total Sets") and {"OT_OVER", "OT_UNDER"} <= o.keys(): (tot if l == "Total Games" else ts).append((o["OT_OVER"]["line"] / 1000, p("OT_OVER"), p("OT_UNDER")))
            elif l in ("Game Handicap", "Set Handicap") and {"OT_ONE", "OT_TWO"} <= o.keys(): (hc if l == "Game Handicap" else sh).append((o["OT_ONE"]["line"] / 1000, p("OT_ONE"), p("OT_TWO")))
            elif l == "Set Betting": cs = {x["label"]: round(x["odds"] / 1000, 2) for x in b["outcomes"] if x.get("odds") and re.match(r"\d-\d$", x["label"])}
        if h: out.append((tour(path), A, H, h[0], h[1], e["start"][:16] + "Z", [book("unibet", "Unibet", h, tot, hc, ts, sh, cs)]))
    return out


def bovada(get, safe):
    out = []
    for g in get("https://www.bovada.lv/services/sports/event/coupon/events/A/description/tennis", lang="en", preMatchOnly="true"):
        path = " / ".join(p["description"] for p in g["path"])
        if SKIP.search(path): continue
        for e in g["events"]:
            P = {bool(c["home"]): c["name"] for c in e.get("competitors", [])}
            if e.get("live") or len(P) != 2 or "/" in e["description"] or " vs " not in e["description"]: continue
            A, H = P[True], P[False]; h, tot, hc, ts, sh, cs = None, [], [], [], [], {}
            for m in [m for q in e["displayGroups"] for m in q["markets"] if m["period"]["description"] == "Match"]:
                O = [(o["type"], o["description"], float(o["price"]["decimal"]), float(o["price"].get("handicap") or 0)) for o in m["outcomes"]]; l = m["description"]; t = {x[0]: x for x in O}
                if l == "Moneyline" and {"H", "A"} <= t.keys(): h = [round(t["H"][2], 2), round(t["A"][2], 2)]
                elif l in ("Total", "Total Sets") and {"O", "U"} <= t.keys(): (tot if l == "Total" else ts).append((t["O"][3], round(t["O"][2], 2), round(t["U"][2], 2)))
                elif l in ("Game Spread", "Set Spread") and {"H", "A"} <= t.keys(): (hc if l == "Game Spread" else sh).append((t["H"][3], round(t["H"][2], 2), round(t["A"][2], 2)))
                elif l == "Set Betting":
                    for k, n, p, _ in O:
                        r = re.search(r"(\d) - (\d)$", n)
                        if r: cs[f"{r[1]}-{r[2]}" if k == "H" else f"{r[2]}-{r[1]}"] = round(p, 2)
            if h: out.append((tour(path), A, H, h[0], h[1], dt.datetime.fromtimestamp(e["startTime"] / 1000, dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), [book("bovada", "Bovada", h, tot, hc, ts, sh, cs)]))
    return out


def turn(b):
    """the same prices with the second player first"""
    ln = lambda z: z and dict(line=0 - z["line"], a=z["b"], b=z["a"]); f = lambda k: k[::-1]
    return {**b, "h2h": b["h2h"][::-1], **{k: ln(b[k]) for k in ("hc", "sh") if k in b}, **({"cs": {f(k): v for k, v in b["cs"].items()}} if b.get("cs") else {})}
