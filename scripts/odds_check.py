import urllib.request, json, time, re, base64, zlib
def g(u, n=1500, q=0):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "soccer-hub/1.0 (https://github.com/pzacsweeps)", "Accept": "*/*"}), timeout=60); b = r.read(); print("OK", u, r.status, len(b), "|", b[:n].decode("utf8", "replace").replace("\n", " ")); return b
    except Exception as e: print("NO", u, e); return b""
g("https://www.soccernews.com/robots.txt", 1500)
def dump(name, b):
    s = base64.b64encode(zlib.compress(b, 9)).decode()
    for i in range(0, len(s), 4000): print("B64", name, s[i:i + 4000])
for l in ("english-premier-league", "spanish-primera-division", "italian-serie-a", "german-bundesliga", "french-ligue-1"):
    b = g(f"https://www.soccernews.com/soccer-stats/{l}/injuries-suspensions/", 100); time.sleep(3); dump(l, b)
g("https://www.buli-tipphilfe.de/robots.txt", 600); b = g("https://www.buli-tipphilfe.de/1-bundesliga-verletzte", 100); dump("buli", b)
b = g("https://huggingface.co/api/datasets/minmaxxxer/atp-wta-matches-with-odds", 3000)
try:
    d = json.loads(b); F = [s["rfilename"] for s in d["siblings"]]; print(F)
    dump("hfreadme", g("https://huggingface.co/datasets/minmaxxxer/atp-wta-matches-with-odds/resolve/main/README.md", 100))
    for f in F:
        if f.endswith(".csv") and "sample" not in f: dump(f.replace("/", "__"), g("https://huggingface.co/datasets/minmaxxxer/atp-wta-matches-with-odds/resolve/main/" + f, 300))
except Exception as e: print("hf", e)
b = g("https://stats.tennismylife.org/tennis-match-database", 10); print(sorted(set(re.findall(r'(?:href|url)[=":\\]+([^"\\]*\.csv)', b.decode("utf8", "replace"))))[:80])
