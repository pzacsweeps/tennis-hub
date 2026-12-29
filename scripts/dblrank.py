"""Doubles rankings: the WTA's whole list, and the ATP's top 20 (Wikipedia, "Current tennis rankings") -> state/doubles/<atpd|wtad>_<date>.txt (rank|name|country|points), read by rankings.py. Keeps the last 60 lists."""
import datetime as dt, glob, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from live import get, safe, ST
O = os.path.join(ST, "doubles"); os.makedirs(O, exist_ok=True)


def wta():
    L = []
    for pg in range(6):
        r = get("https://api.wtatennis.com/tennis/players/ranked", page=pg, pageSize=100, type="rankDoubles", sort="asc", metric="DOUBLES"); L += r; time.sleep(.4)
        if len(r) < 100: break
    d = L[0]["rankedAt"][:10]; open(f"{O}/wtad_{d}.txt", "w", encoding="utf8").write("\n".join(f"{x['ranking']}|{x['player']['fullName']}|{x['player']['countryCode']}|{int(x['points'])}" for x in L)); print("WTA doubles", d, len(L))


def atp():
    w = get("https://en.wikipedia.org/w/api.php", action="parse", page="Current tennis rankings", prop="wikitext", format="json", formatversion=2)["parse"]["wikitext"]; s = w[w.index("begin=ATP doubles ranking"):w.index("end=ATP doubles ranking")]
    d = re.search(r"As of\|(\d{4})\|0?(\d+)\|0?(\d+)", s); L, r = [], 0
    for row in s.split("\n|-")[1:]:
        m = re.search(r"flagathlete\|\[\[(?:[^|\]]*\|)?([^\]]+)\]\]\|([A-Z]{3})\}\}\s*\|\|\s*([\d,]+)", row)
        if not m: continue
        n = re.match(r"\s*\|\s*(?:\[\[[^|]*\|)?(\d+|=)", row); r = r if n and n[1] == "=" else int(n[1]) if n else len(L) + 1; L.append(f"{r}|{m[1]}|{m[2]}|{m[3].replace(',', '')}")
    if len(L) >= 15: day = "%s-%02d-%02d" % (d[1], int(d[2]), int(d[3])); open(f"{O}/atpd_{day}.txt", "w", encoding="utf8").write("\n".join(L)); print("ATP doubles", day, len(L))


safe(wta); safe(atp)
for g in ("atpd", "wtad"):
    for f in sorted(glob.glob(f"{O}/{g}_*.txt"))[:-60]: os.remove(f)
