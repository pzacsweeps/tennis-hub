"""Doubles rankings: the WTA's whole list, and the ATP's (its weekly PDF report; if that fails the top 20 on Wikipedia) -> state/doubles/<atpd|wtad>_<date>.txt (rank|name|country|points), read by rankings.py. Keeps the last 60 lists."""
import datetime as dt, glob, os, re, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from live import get, safe, ST, UA
O = os.path.join(ST, "doubles"); os.makedirs(O, exist_ok=True)


def wta():
    L = []
    for pg in range(6):
        r = get("https://api.wtatennis.com/tennis/players/ranked", page=pg, pageSize=100, type="rankDoubles", sort="asc", metric="DOUBLES"); L += r; time.sleep(.4)
        if len(r) < 100: break
    d = L[0]["rankedAt"][:10]; open(f"{O}/wtad_{d}.txt", "w", encoding="utf8").write("\n".join(f"{x['ranking']}|{x['player']['fullName']}|{x['player']['countryCode']}|{int(x['points'])}" for x in L)); print("WTA doubles", d, len(L))


def pdf():
    """the ATP's own report, every Monday: the complete list"""
    import io, pypdf
    with urllib.request.urlopen(urllib.request.Request("https://www.protennislive.com/posting/ramr/doubles_numerical_entry.pdf", headers=UA), timeout=60) as r: R = pypdf.PdfReader(io.BytesIO(r.read()))
    T = "\n".join(p.extract_text() for p in R.pages); d = dt.datetime.strptime(re.search(r"Rankings Date:\s*(\w{3} \d+, \d{4})", T)[1], "%b %d, %Y").date().isoformat(); L = []
    for m in re.finditer(r"^(\d+) (?:T )?\s*([^,\n]+), ([^(\n]*?)(?: \(([A-Z]{3})\))? (\d+) (\d+) \d+ \d+$", T, re.M): L.append(f"{m[1]}|{m[3].strip()} {m[2].strip()}|{m[4] or ''}|{m[5]}")
    if len(L) < 1000: raise ValueError(f"only {len(L)} rows")
    open(f"{O}/atpd_{d}.txt", "w", encoding="utf8").write("\n".join(L)); print("ATP doubles", d, len(L), "last rank", L[-1].split("|")[0]); return d


def atp():
    w = get("https://en.wikipedia.org/w/api.php", action="parse", page="Current tennis rankings", prop="wikitext", format="json", formatversion=2)["parse"]["wikitext"]; s = w[w.index("begin=ATP doubles ranking"):w.index("end=ATP doubles ranking")]
    d = re.search(r"As of\|(\d{4})\|0?(\d+)\|0?(\d+)", s); L, r = [], 0
    for row in s.split("\n|-")[1:]:
        m = re.search(r"flagathlete\|\[\[(?:[^|\]]*\|)?([^\]]+)\]\]\|([A-Z]{3})\}\}\s*\|\|\s*([\d,]+)", row)
        if not m: continue
        n = re.match(r"\s*\|\s*(?:\[\[[^|]*\|)?(\d+|=)", row); r = r if n and n[1] == "=" else int(n[1]) if n else len(L) + 1; L.append(f"{r}|{m[1]}|{m[2]}|{m[3].replace(',', '')}")
    if len(L) >= 15: day = "%s-%02d-%02d" % (d[1], int(d[2]), int(d[3])); open(f"{O}/atpd_{day}.txt", "w", encoding="utf8").write("\n".join(L)); print("ATP doubles", day, len(L))


safe(wta)
if not safe(pdf): safe(atp)
for g in ("atpd", "wtad"):
    for f in sorted(glob.glob(f"{O}/{g}_*.txt"))[:-60]: os.remove(f)
