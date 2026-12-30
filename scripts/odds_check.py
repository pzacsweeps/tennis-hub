"""Weekly list of player moves -> transfers.json. Asked with every run, works once a week (Monday from 7:00 UK time, or as soon as possible after)
and only from one month before the season starts until it ends.
python3 transfers.py nba|nfl|euroleague|soccer [--force]
Sources: ESPN transactions (NBA, NFL), the league's own registrations (EuroLeague), soccernews.com (soccer).
{"wk": ISO week of the last update, "upd": day, "m": [...]}; NBA and NFL: [day, team, kind, text, practice squad 0/1]; EuroLeague and soccer: [day, player, position, from, to, fee, league, from-key, to-key]"""
import datetime as dt, html, json, os, re, sys, time, urllib.request
from zoneinfo import ZoneInfo
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WEEKS = 12
# one month before the first match - the last match (month, day)
SEASON = {"nfl": ((8, 9), (2, 16)), "nba": ((9, 20), (6, 22)), "euroleague": ((8, 24), (5, 31)), "soccer": ((7, 14), (6, 1))}
OUT = {"nfl": "data/transfers.json", "nba": "data/transfers.json", "euroleague": "data/transfers.json", "soccer": "state/transfers.json"}


def get(u, raw=0):
    r = urllib.request.Request(u, headers={"User-Agent": "stats-hub/1.0 (+https://github.com/pzacsweeps)"}); b = urllib.request.urlopen(r, timeout=60).read().decode("utf8", "replace"); return b if raw else json.loads(b)


def inseason(k, d):
    a, b = SEASON[k]; x = (d.month, d.day); return x >= a or x <= b


def start(k, d):
    a = SEASON[k][0]; s = dt.date(d.year, *a); return max(s if s <= d else dt.date(d.year - 1, *a), d - dt.timedelta(weeks=WEEKS)).isoformat()


def due(k, now, old):
    d = now.date(); w = "%d-%02d" % d.isocalendar()[:2]
    return w if inseason(k, d) and old.get("wk") != w and not (d.weekday() == 0 and now.hour < 7 and old.get("m")) else None


KIND = [("trade", r"Acquired|Traded|Sent"), ("out", r"Waived|Released|Terminated|Cut|Bought|Renounced|Voided"), ("in", r"Signed|Re-signed|Claimed|Agreed|Added|Converted|Extended|Promoted")]


def espn(sport, lo):
    out, page = [], 1
    while page < 40:
        d = get(f"https://site.api.espn.com/apis/site/v2/sports/{sport}/transactions?limit=100&page={page}"); T = d.get("transactions", [])
        for t in T:
            day = t["date"][:10]; tm = (t.get("team") or {}).get("abbreviation")
            if day < lo or not tm: continue
            for x in re.split(r"(?<=[a-zI\d)])\.\s+(?=[A-Z][\w-]*(?:ed|nt|ut|ht)\b)", t["description"].strip()):
                x = x.strip().rstrip("."); k = next((k for k, r in KIND if re.match(rf"(?:{r})\b", x)), None)
                if k == "trade" and x.startswith("Sent") and not re.search(r"exchange|trade", x): k = None
                if not k or re.search(r"\b(coach|coordinator|general manager|president)\b", x, re.I): continue
                x += "." if re.search(r"\b(Jr|Sr)$", x) else ""
                out.append([day, tm, k, x, 1 if re.search(r"(?:from|to) (?:the|their|its) practice squad|practice squad contract", x) else 0])
        if not T or min(t["date"][:10] for t in T) < lo or page >= d.get("pageCount", 1): break
        page += 1; time.sleep(.5)
    S = set(); return [r for r in out if not (tuple(r) in S or S.add(tuple(r)))]


SMALL = {"FC", "BC", "CB", "KK", "AS", "SC", "BK", "NBA", "TCU", "LDLC", "ASVEL", "USA", "UCLA", "AEK", "PAOK", "CSKA", "JL", "MHP", "II", "SK", "SLUC", "UCAM", "CSP", "BBL", "TJ", "BH", "KC", "LA"}


def nice(s):
    s = re.sub(r"\s+", " ", re.sub(r"acquista biglietti|nba g ?-?league|g ?-?league", "", s or "", flags=re.I)).strip(" -")
    return " ".join(w if w in SMALL or not w.isupper() else "-".join(p.capitalize() for p in w.split("-")) for w in s.split())


def person(n):
    a, _, b = n.partition(","); return re.sub(r"\b(Mc)([a-z])", lambda m: m[1] + m[2].upper(), nice(f"{b.strip()} {a.strip()}"))


def words(s): return {w for w in re.findall(r"[a-z]+", re.sub(r"[^\x00-\x7f]", "", s.lower())) if len(w) > 3 and w not in ("basket", "basketball", "club", "tel", "istanbul", "team")}


def euroleague(lo, today):
    y = today.year - (today.month < 7); L = [x for x in get(f"https://api-live.euroleague.net/v2/competitions/E/seasons/E{y}/people?limit=3000")["data"] if x["type"] == "J"]
    I, O = [], []
    for x in L:
        c = x["club"]; row = dict(p=x["person"]["code"], n=person(x["person"]["name"]), pos=x.get("positionName") or "", c=c["code"], cn=c["abbreviatedName"] or c["name"], last=nice(x.get("lastTeam")))
        s, e = x["startDate"][:10], (x.get("endDate") or "9999")[:10]
        if s >= lo: I.append((s, row))
        if not x["active"] and lo <= e <= today.isoformat(): O.append((e, row))
    out, used = [], set()
    for d, r in I:
        m = next((i for i, (e, q) in enumerate(O) if i not in used and q["p"] == r["p"] and q["c"] != r["c"] and abs((dt.date.fromisoformat(e) - dt.date.fromisoformat(d)).days) <= 45), None)
        if m is not None: used.add(m); q = O[m][1]; out.append([d, r["n"], r["pos"], q["cn"], r["cn"], "", "", q["c"], r["c"]])
        elif not (words(r["last"]) & words(r["cn"])): out.append([d, r["n"], r["pos"], r["last"], r["cn"], "", "", "", r["c"]])
    return out + [[e, q["n"], q["pos"], q["cn"], "", "", "", q["c"], ""] for i, (e, q) in enumerate(O) if i not in used]


def soccer(lo):
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    txt = lambda s: html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", s))).strip(); out = []
    for lg, p in {"epl": "english-premier-league", "liga": "spanish-la-liga", "seriea": "italian-serie-a", "bund": "german-bundesliga", "ligue1": "french-ligue-1"}.items():
        s = get(f"https://www.soccernews.com/soccer-transfers/{p}-transfers/", 1); n = 0
        for r in re.findall(r'<tr class="sn-transfer-row">(.*?)</tr>', s, re.S):
            c = {k: v for k, v in re.findall(r'<td class="table-(\w+)"[^>]*>(.*?)</td>', r, re.S)}; m = re.match(r"(\d\d)-(\d\d)-(\d\d)", txt(c.get("when", "")))
            if not m: continue
            d = f"20{m[3]}-{m[2]}-{m[1]}"; pl, _, pos = c["player"].partition("<br"); fee = txt(c.get("price", ""))
            if d >= lo: out.append([d, txt(pl), txt("<br" + pos), txt(c["from"]), txt(c["to"]), "" if fee in ("Unknown", "-", "N/A") else fee, lg, "", ""]); n += 1
        print(lg, n); time.sleep(3)
    S = set(); return [r for r in out if not (tuple(r[:5]) in S or S.add(tuple(r[:5])))]


def main(k, force):
    f = os.path.join(ROOT, OUT[k]); old = json.load(open(f)) if os.path.exists(f) else {}; now = dt.datetime.now(ZoneInfo("Europe/London")); w = due(k, now, old)
    if not w and not force: print("transfers: not due"); return
    lo = start(k, now.date()); M = espn("basketball/nba", lo) if k == "nba" else espn("football/nfl", lo) if k == "nfl" else euroleague(lo, now.date()) if k == "euroleague" else soccer(lo)
    if not M and old.get("m"): print("transfers: nothing read, the old list stays"); return
    M.sort(key=lambda r: r[0], reverse=True); json.dump({"wk": w or old.get("wk", ""), "upd": now.date().isoformat(), "m": M}, open(f, "w"), ensure_ascii=False, separators=(",", ":")); print("transfers:", len(M))



import gzip,base64
now=dt.datetime.now(ZoneInfo("Europe/London")).date(); R={}
for k,f in {"nba":lambda lo:espn("basketball/nba",lo),"nfl":lambda lo:espn("football/nfl",lo),"euroleague":lambda lo:euroleague(lo,now),"soccer":soccer}.items():
    try: R[k]=f(start(k,now)); print(k,len(R[k]))
    except Exception as e: print(k,repr(e)[:300])
b=base64.b64encode(gzip.compress(json.dumps(R,ensure_ascii=False).encode())).decode(); print("BEGIN")
for i in range(0,len(b),4000): print("B64:"+b[i:i+4000])
