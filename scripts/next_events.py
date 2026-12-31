"""Calendar of the coming events -> data/next.json, each tied to last season's edition of the same event."""
import json, re, sys, unicodedata, datetime as dt
src, today = sys.argv[1], sys.argv[2]
nk = lambda s: re.sub(r"[^a-z ]", "", unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower())
STOP = set("the by of open tennis cup presented international championships championship tournament atp wta challenger classic bank masters ladies trofeo copa internazionali di citta grand prix series del".split())
ev = [e for e in json.load(open("data/events.json")) if e[3] >= int(today[:4]) - 1]
lim = (dt.date.fromisoformat(today) + dt.timedelta(369)).isoformat(); out = []; seen = set()
cal = json.load(open(src))["tournaments"]; here = __file__.rsplit("/", 1)[0]
# confirmed Challengers (Wikipedia's season page) take the place of the expected ones in the weeks that list covers
CH = [x.split("|") for x in open(here + "/challengers_2027.txt", encoding="utf-8").read().split("\n") if x]; full = "2027-02-07"
cal = [t for t in cal if not (t["tour"] == "Challenger" and t["start"] <= full)]
cal += [dict(start=a, end=(dt.date.fromisoformat(a) + dt.timedelta(6)).isoformat(), name=n, city=c, tour="Challenger", tier="Challenger " + k, surface={"H": "Hard", "I": "Indoor", "C": "Clay"}[s]) for a, n, c, k, s in CH]
# ATP 2027: levels the source has wrong, and two men's events it only lists together with the women's
LV27 = {"rotterdam": "ATP 500", "geneva": "ATP 250", "los cabos": "ATP 250", "mifel": "ATP 250", "abn amro": "ATP 500"}
for t in cal:
    if t["tour"] == "ATP" and t["start"][:4] == "2027":
        for c, v in LV27.items():
            if c in nk((t.get("venue") or "") + " " + (t.get("city") or "") + " " + t["name"]): t["tier"] = v; t["headline_tier"] = v
for a, b, n, c, s in (("2027-06-14", "2027-06-20", "HSBC Championships", "London", "Grass"), ("2027-09-29", "2027-10-05", "China Open", "Beijing", "Hard")):
    if not any(t["tour"] == "ATP" and t["start"] == a and not t.get("projected") and c in str(t) for t in cal): cal.append(dict(start=a, end=b, name=n, city=c, tour="ATP", tier="ATP 500", surface=s))
import collections, collections.abc
import pycountry
IOC = {"GER": "DE", "SUI": "CH", "NED": "NL", "POR": "PT", "CRO": "HR", "DEN": "DK", "GRE": "GR", "BUL": "BG", "SLO": "SI", "LAT": "LV", "RSA": "ZA", "CHI": "CL", "PAR": "PY", "URU": "UY", "PHI": "PH", "INA": "ID", "MAS": "MY", "VIE": "VN", "UAE": "AE", "KSA": "SA", "PUR": "PR", "GUA": "GT", "ESA": "SV", "MON": "MC", "BRN": "BH"}
CITY = {"los angeles": "CL", "pune": "IN", "perth": "AU", "bergamo": "IT", "hua hin": "TH", "foggia": "IT", "miami": "US", "manila": "PH"}


def land(t, city, p):
    """ISO code of the country: named by the calendar, else last season's edition, else a few towns by hand"""
    if "hong kong" in city.lower(): return "HK"
    x = (t.get("country") or city.rpartition(",")[2] if "," in city or t.get("country") else "").strip()
    if len(x) == 3 and x.isupper():
        c = pycountry.countries.get(alpha_3=x); c = IOC.get(x) or (c and c.alpha_2)
        if c: return c
    c = pycountry.countries.get(name=x) if x else None
    return c.alpha_2 if c else {"United States": "US", "Great Britain": "GB", "Czech Republic": "CZ", "Turkey": "TR", "South Korea": "KR"}.get(x) or CITY.get(nk(city.split(",")[0]).strip()) or (p[9] if p else None)


newest = {}
for e in ev:
    k = (e[2], e[0].split("-", 1)[1])
    if k not in newest or e[3] > newest[k][3]: newest[k] = e
for t in cal:
    if t["end"] < today or t["start"] > lim or t["end"][:4] > lim[:4]: continue
    tours = [x[0].lower() for x in t.get("tours", [t["tour"]])]; tier = t.get("headline_tier") or t["tier"]; city = t.get("venue") or t.get("city") or ""
    if len(tours) > 1 and t.get("projected") and "Slam" not in tier: continue            # last year's combined entry, the confirmed ones are listed apart
    if "United Cup" in t["name"]: tours = ["a", "w"]; tier = "Team"
    for tour in tours:
        g = "w" if tour == "w" else "a"; low = "125" in tier if g == "w" else tour == "c"
        lv = ("125" if g == "w" else "CH") if low else None
        w = set(nk(t["name"]).split()) - STOP; best = (0, None)
        for e in ev:
            if e[2] != g or (e[4] in ("125", "CH")) != low: continue
            c = nk(e[8]).strip(); s = 3 * bool(c and (nk(city).startswith(c) or c in nk(t["name"]))) + 2 * len(w & (set(nk(e[1]).split()) - STOP))
            gap = abs((dt.date.fromisoformat(t["start"]).timetuple().tm_yday - dt.date.fromisoformat(e[6]).timetuple().tm_yday)); s -= min(gap, 365 - gap) / 40
            if s > best[0]: best = (s, e)
        p = newest[(best[1][2], best[1][0].split("-", 1)[1])] if best[0] >= 1.5 else None
        if p and p[4] in ("GS",) and "Slam" not in tier: p = None
        k = (tour, t["start"], p[0] if p else t["name"])
        if k in seen: continue
        seen.add(k); nm = re.sub(r"\s+(presented|présenté|presentado|powered) (by|par|por) .*|\s+by .*|^20\d\d\s+|\s+20\d\d\b|\s+·.*|\s+- 's$", "", t["name"], flags=re.I); nm = nm.title() if nm.isupper() else nm
        out.append([nm, "125" if g == "w" and low else "ch" if low else "wta" if g == "w" else "atp", "Grand Slam" if "Slam" in tier else "Team" if tier == "Team" else (("WTA " if g == "w" else "ATP ") + p[4] if p and p[4].isdigit() and tier[:3] != ("WTA" if g == "w" else "ATP") and not low else tier), {"C": "C", "I": "I"}.get({"Clay": "C", "Indoor": "I"}.get(t.get("surface")) or (p[5] if p else ""), p[5] if p else None) or {"Clay": "C", "Grass": "G", "Indoor": "I"}.get(t.get("surface"), "H"), t["start"], t["end"], re.sub(r",.*", "", city) or (p[8] if p else ""), p[0] if p else None, bool(t.get("projected")), p[10] if p else None, p[11] if p else None, p[12] if p else None, p[14] if p else None, p[15] if p else None, land(t, city, p)])
sure = {(x[1], x[7]) for x in out if x[7] and not x[8]}; out = [x for x in out if not (x[8] and (x[1], x[7]) in sure)]      # expected entry of an event that is confirmed elsewhere
out.sort(key=lambda x: x[4]); json.dump(out, open("data/next.json", "w"), separators=(",", ":"), ensure_ascii=False); print(len(out), sum(1 for x in out if x[7]))
import os
# a tournament without an edition of last season gets a page of its own
for x in out:
    if x[7] or x[2] == "Team": continue
    g = "w" if x[1] in ("wta", "125") else "a"; i = f"{g}{int(x[5][:4]) - 1}-n{nk(x[0] + x[4][5:7]).replace(' ', '')[:24]}{x[4][5:7]}"; m = re.search(r"\d+", x[2])
    json.dump(dict(id=i, t=g, n=x[0], y=int(x[5][:4]) - 1, ser=g + i.split("-", 1)[1], city=(x[6] or "").split(",")[0], cc=None, c2=x[14] if len(x) > 14 else None, alt=None, tz=None, s=x[3], lv="CH" if x[1] == "ch" else "125" if x[1] == "125" else m[0] if m else "250", a=x[4], b=x[5], dr=32, pm=0, cur="", sp=None, spl=None, pl={}, m=[], md=[], qd=[], rr=[], past=[], hist=[]), open(f"data/e/{i}.json", "w"), separators=(",", ":"), ensure_ascii=False); x[7] = i
json.dump(out, open("data/next.json", "w"), separators=(",", ":"), ensure_ascii=False)
tz = {}
for x in out:
    if x[7]:
        try: tz[x[7]] = json.load(open(f"data/e/{x[7]}.json")).get("tz")
        except OSError: pass
os.makedirs("state", exist_ok=True)
cal = [[f"{x[7][0]}{x[5][:4]}-{x[7].split('-', 1)[1]}" if x[7] else x[0], x[4], x[5], tz.get(x[7])] for x in out]
cal += [[e[0], e[6], e[7], None] for e in ev if e[7] >= today and e[0] not in {c[0] for c in cal}]
lim2 = (dt.date.fromisoformat(today) + dt.timedelta(24)).isoformat(); json.dump([[x[5][:4], x[0] + " " + (x[6] or "")] for x in out if x[4] <= lim2], open("state/names.json", "w"), ensure_ascii=False)      # watch.py: which Wikipedia pages count
json.dump(cal, open("state/calendar.json", "w"), separators=(",", ":"), ensure_ascii=False)
