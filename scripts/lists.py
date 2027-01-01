"""Entry lists of ATP, Challenger and Grand Slam tournaments (the ATP shows them only to players): spaziotennis.com (open WordPress feed) and livetennis.it (articles).
Both -> [{"src","at","tour":"a|w","ch":bool,"slam":bool,"start":"YYYY-MM-DD","town","M":[[name, tag]],"Q":[…],"out":[name]}]; kept in state/lists.json by watch.py, used by entries.py"""
import datetime as dt, html, re
MON = {m: i + 1 for i, m in enumerate("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split())}
IT = {"lione": "lyon", "coblenza": "koblenz", "marsiglia": "marseille", "barcellona": "barcelona", "monaco di baviera": "munich", "monaco": "munich", "montecarlo": "monte carlo", "ginevra": "geneva", "lussemburgo": "luxembourg", "stoccarda": "stuttgart", "amburgo": "hamburg", "vienna": "vienna", "basilea": "basel", "stoccolma": "stockholm", "bruxelles": "brussels", "anversa": "antwerp", "parigi": "paris", "londra": "london", "pechino": "beijing", "roma": "rome", "marrakesh": "marrakech", "citta del messico": "mexico city", "siviglia": "seville", "praga": "prague", "zagabria": "zagreb", "atene": "athens", "lisbona": "lisbon", "salonicco": "thessaloniki", "ginevra": "geneva", "tolosa": "toulouse", "friburgo": "freiburg", "montreal": "montreal", "maiorca": "mallorca", "varsavia": "warsaw", "strasburgo": "strasbourg"}
SLAM = {"australian open": "australian open", "roland garros": "roland garros", "wimbledon": "wimbledon", "us open": "us open"}
split = lambda b: [x for x in (re.sub(r"\s+", " ", t).strip() for t in html.unescape(re.sub(r"<[^>]+>", "\n", re.sub(r"(?s)<(script|style).*?</\1>", " ", b))).replace("’", "'").split("\n")) if x]


lines = lambda b: split(re.sub(r"</?(?:span|strong|b|em|i|u|del|s|a|font|sup)\b[^>]*>", "", b))      # only paragraphs and line breaks end a line


def town(s):
    from live import plain
    s = re.sub(r"\b(entry|list|qualificazioni|atp|wta|challenger|uomini|donne|maschile|femminile|aggiornata|\d+)\b", " ", plain(re.sub(r"\d+", " ", s))); s = " ".join(s.split()); return IT.get(s, s)


def start(s, year):
    """the first day of "18-24 gennaio", "dal 30 gennaio al 5 febbraio", "Settimana del 4 gennaio 2027" """
    m = re.search(r"(\d{1,2})\s*(?:°)?\s*(?:(?:-|–|al|all')\s*\d{1,2}\s*)?(" + "|".join(MON) + r")(?:\s+(20\d\d))?", s, re.I)
    if not m: return None
    try: return dt.date(int(m[3] or year), MON[m[2].lower()], int(m[1])).isoformat()
    except ValueError: return None


PL = re.compile(r"^((?:OUT|IN|WC|PR#?|NG|SE|JR|LL|ALT)\s+)*(?:\d+\.?\s+)?((?:OUT|WC|PR#?|NG)\s+)*([^\W\d_][^,()\d]*?)\s*,\s*([^\W\d_][^()\d]*?)(?:\s+\(\d+\))?(?:\s+([A-Z]{3}))?(?:\s+(PR|NG|WC|SE)?\s*(\d+)?)?\s*(\(.*\)|OUT|WC)?$")


def spazio(p):
    """a post of the feed (title, content, modified)"""
    t = html.unescape(p["title"]["rendered"]).replace("’", "'"); y = re.search(r"20\d\d", t); L = lines(p["content"]["rendered"]); out = []; cur = None; sec = None
    if not y or not re.match("entry list", t, re.I): return []
    txt = " ".join(L); slam = next((v for k, v in SLAM.items() if k in t.lower()), ""); tour = "w" if re.search(r"\bwta\b|donne|femminile", t, re.I) else "a"; at = p["modified"]
    txt0 = txt[:1500]; d = start((re.search(r"(?:\(|dal(?:l')?\s*)\s*\d.*", txt0) or [txt0])[0], y[0])
    for x in L:
        x = re.sub(r"\s*#\s*(?=[\d\s]*[^\W\d_])", " ", x).strip(); u = x.upper()
        if u.startswith("ENTRY LIST") and not re.search(r"CHALLENGER WEEK|ENTRY LIST 20\d\d$", u):
            cur = dict(src="spaziotennis.com", at=at, tour=tour, ch="CHALLENGER" in u or "challenger" in t.lower(), slam=bool(slam), start=d, town=slam or town(x), M=[], Q=[], out=[]); out.append(cur); sec = "Q" if "QUALIFICAZ" in u else "M"; continue
        if not cur: continue
        if re.match(r"(QUALIFICAZIONI|QUALIFICATION)", u) and "," not in u: sec = "Q"; continue
        if re.match(r"ALTERNAT", u): sec = "alt" + (sec or "M")[-1]; continue
        if re.match(r"(WILD ?CARD|WC)\b", u) and "," not in u: sec = "M"; continue
        m = PL.match(x)
        if not m or not sec: continue
        if sec[:3] == "alt":                                             # a reserve who has moved up
            if re.match(r"IN\b", x): cur[sec[-1]].append([f"{m[4].strip()} {m[3].strip()}", ""])
            continue
        n = f"{m[4].strip()} {m[3].strip()}"; c = re.match(r"(.*?)\s+([A-Z]{3})\s+([^,]+)$", n); tag = next((q for q in ("WC", "NG", "SE", "PR") if re.search(rf"\b{q}", x)), "")
        if re.match(r"OUT\b", x) or re.search(r"\bOUT$", x):
            if "MAIN DRAW" not in u: cur["out"].append(n) if sec == "M" else None
            continue
        cur[sec].append([n, tag])
    return [x for x in out if x["town"] and len(x["M"]) + len(x["Q"]) >= 8]


FLAG = re.compile("^(?:[\U0001F1E6-\U0001F1FF]{2}|\U0001F3F3\ufe0f?)\\s*")


def livetennis(b, url):
    """an article; every list stands twice, first the Italians only, so the last one of a tournament counts"""
    i = b.find("</h1>"); i = b.find("Nessun commento", i) if i < 0 else i; L = split(b[i:] if i > 0 else b); E = next((j for j, x in enumerate(L) if x.startswith("TAG:") or "Lascia un commento" in x or "Annulla risposta" in x), len(L)); L = L[:E]
    a = next((re.search(r"(\d\d)/(\d\d)/(20\d\d) (\d\d:\d\d)", x) for x in L[:40] if re.search(r"\d\d/\d\d/20\d\d \d\d:\d\d", x)), None)
    if not a: return []
    at = f"{a[3]}-{a[2]}-{a[1]}T{a[4]}:00"; q = re.search(r"(?:Liste del|Verifica del|Situazione al)\s+(\d+ \w+ 20\d\d)", " ".join(L)); q = q and start(q[1], a[3]); at = max(at, f"{q}T00:00:00") if q else at
    T = {}; cur = None; sec = None; d = None; mark = ""; got = None
    for prev, x in zip([""] + L, L):
        if re.search(r"(?:settimana del|·|^)\s*\d{1,2}\s*(?:[-–]\s*\d{1,2}\s*)?(?:%s) 20\d\d" % "|".join(MON), x, re.I) and not re.match(r"(Liste|Verifica|Situazione)", x): d = start(x, a[3]) or d
        y = FLAG.sub("", x); h = re.match(r"(ATP|WTA|Challenger)\s+(?:Masters\s+)?(\d{2,4})\s+(.{3,40})$", y)
        if h and not re.search(r"[·:]", y): cur = T[h[1] + town(h[3])] = dict(src="livetennis.it", at=at, tour="w" if h[1] == "WTA" else "a", ch=h[1] == "Challenger", slam=False, start=d, town=town(h[3]), M=[], Q=[], out=[], url=url); sec = None; continue
        if not cur: continue
        l = y.lower()
        if re.match(r"(alternates|riserve)", l): sec = None; got = None; continue
        if re.match(r"(main draw|wild ?card)", l): sec = "W" if l.startswith("wild") else "M"; got = None; continue
        if re.match(r"qualificazioni", l): sec = "Q"; got = None; continue
        if not sec: continue
        if re.fullmatch(r"(OUT|IN|IN MD)", y): mark = y; continue
        m = re.match(r"\((PR|NG|WC|SE)\)$|^(WC|PR|NG)$", y)
        if m and got: got[1] = m[1] or m[2]; continue
        if re.match(r"\(Passa al main|\(Nel", y): continue
        if y == "" or re.fullmatch(r"[\d.·\s—-]+", y) or not re.fullmatch(r"[^\W\d_][\w.'\- ]{3,45}", y) or len(y.split()) < 2 or re.match(r"(Giocatore|Ranking|Pos|nessun|Nessun|forfait|Le |I |Per )", y): continue
        flagged = FLAG.match(x) or FLAG.fullmatch(prev + " ") or FLAG.fullmatch(prev)
        if flagged:
            if mark == "OUT": cur["out"].append(y) if sec == "M" else None; got = None
            elif mark != "IN MD" or sec == "M": got = [y, "WC" if sec == "W" else ""]; cur["M" if sec == "W" else sec].append(got)
            mark = ""
    return [x for x in T.values() if len(x["M"]) + len(x["Q"]) >= 8]
