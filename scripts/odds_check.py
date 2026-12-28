"""By hand: which sources answer from GitHub (prices, player details, old prices). Prints only names, sizes and samples, never a key."""
import json, urllib.request, urllib.error
UA = {"User-Agent": "Mozilla/5.0 (compatible; tennis-hub/1.0; +https://github.com/pzacsweeps/tennis-hub)", "Accept": "application/json, text/html, */*"}
def t(name, url, n=700, f=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r: b = r.read(); print("OK ", name, r.status, r.headers.get("Content-Type"), len(b)); s = f(b) if f else b[:n].decode("utf8", "replace"); print("    ", str(s)[:n].replace("\n", " "))
    except urllib.error.HTTPError as e: print("NO ", name, e.code, e.read()[:100])
    except Exception as e: print("NO ", name, type(e).__name__, str(e)[:120])
import re
def around(b, w, n=600, k=2):
    x = b.decode("utf8", "replace"); return [x[max(0, m.start() - n // 2):m.start() + n // 2] for m in list(re.finditer(w, x))[:k]]
t("rg list", "https://www.rolandgarros.com/en-us/players", 6000, lambda b: (sorted(set(re.findall(rb'/en-us/players/[^"?#]+', b)))[:12], len(set(re.findall(rb'/en-us/players/[^"?#]+', b))), around(b, "(?i)sinner", 1200, 2), around(b, "(?i)backhand|weight", 800, 2)))
for u in ("https://www.rolandgarros.com/en-us/players/48760/jannik-sinner", "https://www.rolandgarros.com/en-us/players/jannik-sinner"): t("rg player", u, 5000, lambda b: around(b, "(?i)backhand|height\"|weight\"|handed", 900, 4))
for u in ("https://www.wtatennis.com/players/324166/elena-rybakina", "https://www.wtatennis.com/players/324166/elena-rybakina/bio"): t("wta page", u, 5000, lambda b: around(b, "(?i)right-handed|backhand|height</|data-height", 700, 4))
for u in ("https://api.wtatennis.com/tennis/players/324166/year/2026", "https://api.wtatennis.com/tennis/players/324166?expand=metadata", "https://api.wtatennis.com/content/wta/player/en/324166", "https://api.wtatennis.com/tennis/players/324166/bio"): t("wta api", u, 900)
t("ta", "https://www.tennisabstract.com/cgi-bin/player-classic.cgi?p=AlexanderShevchenko", 1500, lambda b: re.findall(rb"var (\w+) ?= ?([^;]{1,60});", b)[:60])
t("ta robots", "https://www.tennisabstract.com/robots.txt"); t("rg robots", "https://www.rolandgarros.com/robots.txt"); t("wta robots", "https://www.wtatennis.com/robots.txt")
t("ausopen", "https://ausopen.com/players", 3000, lambda b: around(b, "(?i)sinner|zverev", 900, 2))
t("usopen", "https://www.usopen.org/en_US/scores/feeds/2026/players/players.json", 1200); t("wimbledon", "https://www.wimbledon.com/en_GB/scores/feeds/2026/players/players.json", 1200)
