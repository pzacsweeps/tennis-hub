"""Every 15 minutes: is there something new for a tournament that is on or about to start? New draw sheets of the tours, new names on Wikipedia, new matches at ESPN.
If so an update starts at once (GITHUB_OUTPUT due). state/pdf/<event>.json keeps the draw sheets, state/watch.json what the last update knew.
The ATP's server allows few requests: four a run, ten seconds apart, and none after it says no."""
import datetime as dt, hashlib, json, os, re, sys, time, urllib.error, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from live import ST, UA, get, plain, safe, espn
import pdfdraw
now = dt.datetime.now(dt.timezone.utc); today = now.date(); J = lambda f, d: json.load(open(f)) if os.path.exists(f) else d
WF = os.path.join(ST, "watch.json"); PD = os.path.join(ST, "pdf"); old = J(WF, {}); new = {"sheets": dict(old.get("sheets", {})), "wiki": dict(old.get("wiki", {})), "espn": []}; first = []; more = []; write = {}
h = lambda x: hashlib.md5(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]; day = dt.date.fromisoformat; os.makedirs(PD, exist_ok=True)
SLAM = {"a580", "a520", "a540", "a560", "a9900", "w901", "w903", "w904", "w905", "w902", "w9900"}

# ---------- draw sheets ----------
A, W = [], []
for k, s, e, _ in J(os.path.join(ST, "calendar.json"), []):
    m = re.fullmatch(r"([aw])(\d{4})-(\d+)", k)
    if not m or m[1] + m[3] in SLAM: continue
    s, e = day(s), day(e); have = J(os.path.join(PD, k + ".json"), {})
    for kind, lo, hi in (("q", s - dt.timedelta(4), s + dt.timedelta(1)), ("m", s - dt.timedelta(3), e + dt.timedelta(1))):
        if lo <= today <= hi and not have.get(kind, {}).get("done"): (A if m[1] == "a" else W).append((k, kind, m[2], m[3]))
t = int(now.timestamp() // 900) * 4 % max(1, len(A)); A = (A[t:] + A[:t])[:4]


def sheet(k, kind, y, no):
    """True: go on, False: the server does not want more"""
    f = os.path.join(PD, k + ".json"); have = write.get(f) or J(f, {}); c = have.get(kind, {})
    u = f"https://www.protennislive.com/posting/{y}/{no}/{'qs' if kind == 'q' else 'mds'}.pdf" if k[0] == "a" else f"https://wtafiles.wtatennis.com/pdf/draws/{y}/{no}/{'QS' if kind == 'q' else 'MDS'}.pdf"
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA["User-Agent"], **({"If-Modified-Since": c["lm"]} if c.get("lm") else {})}), timeout=40) as r: d, lm = r.read(), r.headers.get("last-modified")
    except urllib.error.HTTPError as e:
        if e.code in (404, 304): return True
        print("  ", u, e.code); return e.code not in (401, 403, 429)
    except Exception as e: print("  ", u, type(e).__name__); return True
    if len(d) < 5000 or lm and lm == c.get("lm"): return True
    p = safe(lambda: pdfdraw.parse(pdfdraw.text(d)))
    if not p or p[0] != (kind == "q"): print("   not readable", u); p = None
    R = p[1] if p else c.get("r"); last = list(R.values())[-1] if R else []
    done = bool(last) and all(isinstance(x, tuple) and isinstance(y_, tuple) and (x[3] or y_[3]) for x, y_ in last) if p else False
    have[kind] = dict(lm=lm, r=R, done=done); write[f] = have
    if p:
        n = h([[r, [x[0] if isinstance(x, tuple) else x for x in m_]] for r, L in R.items() for m_ in L]); q = f"{k} {kind}"
        if n != new["sheets"].get(q): (more if q in new["sheets"] else first).append(q); new["sheets"][q] = n
    return True


for L, gap in ((W[:16], 1.5), (A, 10)):
    for i, x in enumerate(L):
        if i: time.sleep(gap)
        if not sheet(*x): break

# ---------- entry lists of the WTA (its own feed has them about two weeks ahead): five tournaments a run ----------
AD = os.path.join(ST, "acc"); os.makedirs(AD, exist_ok=True); E5 = [x for x in J(os.path.join(ST, "calendar.json"), []) if re.fullmatch(r"w\d{4}-\d+", x[0]) and today < day(x[1]) <= today + dt.timedelta(42)]
t = int(now.timestamp() // 900) * 5 % max(1, len(E5)); new.setdefault("lists", dict(old.get("lists", {})))
for k, *_ in (E5 if os.environ.get("DUE") == "manual" else (E5[t:] + E5[:t])[:5]):
    time.sleep(1.5)
    try: d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.wtatennis.com/tennis/tournaments/{k.split('-')[1]}/{k[1:5]}/players", headers={"User-Agent": UA["User-Agent"]}), timeout=30))
    except urllib.error.HTTPError as e:
        print("   WTA list", k, e.code)
        if e.code in (401, 403, 429): break
        continue
    except Exception as e: print("   WTA list", k, type(e).__name__); continue
    L = {"M": [], "Q": []}
    for v in d.get("events", []):
        if v.get("eventTypeCode") == "LS":
            for p in v["eventPlayers"]:
                if p.get("entryType") in L: L[p["entryType"]].append(p["players"][0]["fullName"])
    if len(L["M"]) < 10: continue                                    # not out yet, or the draw has taken its place
    L = {q: sorted(x) for q, x in L.items()}; n = h(L)
    if n != new["lists"].get(k): (more if k in new["lists"] else first).append("entries " + k); new["lists"][k] = n; write[os.path.join(AD, k + ".json")] = L

# ---------- entry lists of the men and the Grand Slams: one small request to Spazio Tennis every time, LiveTennis every three hours ----------
import lists
LF = os.path.join(ST, "lists.json"); K = J(LF, {}); K0 = json.dumps(K, sort_keys=True)
def keep(L):
    for x in L:
        if x["start"] and x["start"] >= (today - dt.timedelta(16)).isoformat(): K["|".join((x["tour"], "c" if x["ch"] else "s" if x["slam"] else "t", x["start"], x["town"], "Q" if not x["M"] else "M", x["src"]))] = x
for p in safe(get, "https://www.spaziotennis.com/wp-json/wp/v2/posts", search="entry list", per_page=20, orderby="modified", _fields="id,modified,link,title,content") or []: keep(safe(lists.spazio, p) or [])
if now.hour % 3 == 0 and now.minute < 15 or os.environ.get("DUE") == "manual":
    page = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA["User-Agent"]}), timeout=40).read().decode("utf8", "replace")
    b = safe(page, "https://www.livetennis.it/") or ""; U = list(dict.fromkeys(u for u in re.findall(r'href="(https://www\.livetennis\.it/post/\d+/[^"]+)"', b) if re.search(r"/(atp-|challenger-)[^/]*(entry-list|situazione-aggiornata)", u)))[:5]
    for u in U: time.sleep(4); keep(safe(lists.livetennis, safe(page, u) or "", u) or [])
K = {k: x for k, x in K.items() if x["start"] >= (today - dt.timedelta(16)).isoformat()}; names = lambda d: {k: [sorted(n for n, _ in x["M"]), sorted(n for n, _ in x["Q"]), sorted(x["out"])] for k, x in d.items()}
a_, b_ = names(json.loads(K0)), names(K); fresh = [k for k in b_ if k not in a_]; first += ["list " + k for k in fresh]; more += ["list " + k for k in b_ if k in a_ and a_[k] != b_[k]]
write[LF] = K

# ---------- Wikipedia: tournament and draw pages changed since the last look; only new names count ----------
GEN = set("the by of open tennis cup presented international championships championship tournament atp wta challenger classic singles women womens mens s men".split()); wds = lambda x: set(plain(x).split()) - GEN; NM = J(os.path.join(ST, "names.json"), [])
near = lambda t: any(t[:4] == y and wds(t[4:]) and wds(t[4:]) <= wds(n) for y, n in NM)
for y in sorted({int(x[0]) for x in NM}):
    for tpl in ("Infobox tennis tournament year", "Infobox tennis tournament event"):
        r = safe(get, "https://en.wikipedia.org/w/api.php", action="query", list="search", srlimit=40, srsort="last_edit_desc", srprop="timestamp", srsearch=f'intitle:"{y}" hastemplate:"{tpl}"', format="json") or {}
        for i, x in enumerate(r.get("query", {}).get("search", [])):
            t, ts = x["title"], x["timestamp"]; o = new["wiki"].get(t)
            if not t.startswith(str(y)) or not near(t) or "oubles" in t or o and o[0] == ts or (now - dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))).days > 2 : continue
            w = ((safe(get, "https://en.wikipedia.org/w/api.php", action="parse", page=t, prop="wikitext", format="json", formatversion=2) or {}).get("parse") or {}).get("wikitext")
            if not w: continue
            n = h(sorted(set(re.findall(r"\[\[([^\]|#]+)", re.sub(r"<ref.*?(?:</ref>|/>)|<!--.*?-->", "", w, flags=re.S)))))
            if not o: first.append(t)
            elif o[1] != n: more.append(t)
            new["wiki"][t] = [ts, n]

# ---------- ESPN: matches with both names ----------
P = set()
for i in range(3):
    for b in safe(espn, today + dt.timedelta(i)) or []:
        for e in b.get("events", []):
            for g in e.get("groupings", []):
                if "ingles" in g["grouping"]["displayName"]:
                    for c in g["competitions"]:
                        n = sorted((x.get("athlete") or {}).get("displayName") or "TBD" for x in c["competitors"])
                        if "TBD" not in n and len(n) == 2: P.add(h(n)); done = c["status"]["type"].get("completed"); P |= {h(n + ["over"])} if done else set()
x = next((x for x in J(os.path.join(ST, "calendar.json"), []) if re.fullmatch(r"a\d{4}-9900", x[0])), None)
if x and x[1] <= today.isoformat() <= x[2]:                          # United Cup: only Wikipedia has it
    import united
    for m in united.ties((((safe(get, "https://en.wikipedia.org/w/api.php", action="parse", page=f"{x[0][1:5]} United Cup", prop="wikitext", format="json", formatversion=2) or {}).get("parse") or {}).get("wikitext")) or ""):
        if m[5] is not None: P.add(h(["uc", m[2], m[3]]))
if P - set(old.get("espn", [])): more.append(f"{len(P - set(old.get('espn', [])))} matches")
new["espn"] = sorted(P) or old.get("espn", [])

due = os.environ.get("DUE", ""); wait = old.get("at") and (now - dt.datetime.fromisoformat(old["at"])).total_seconds() < 1700
print("new:", first, "more:", more)
if not due and (first or more and not wait): due = "news " + now.strftime("%Y-%m-%dT%H:%M")
if due:
    for f, x in write.items(): json.dump(x, open(f, "w"), separators=(",", ":"), ensure_ascii=False)
    lim = (today - dt.timedelta(40)).isoformat(); new["wiki"] = {t: x for t, x in new["wiki"].items() if x[0] >= lim}; new["at"] = now.isoformat(timespec="seconds"); json.dump(new, open(WF, "w"), separators=(",", ":"), ensure_ascii=False)
    ids = {x[0] for x in J(os.path.join(ST, "calendar.json"), [])}
    for D in (PD, AD):
        for f in os.listdir(D):
            if ids and f[:-5] not in ids: os.remove(os.path.join(D, f))
print("due:", due)
if os.environ.get("GITHUB_OUTPUT"): open(os.environ["GITHUB_OUTPUT"], "a").write(f"due={due}\n")
