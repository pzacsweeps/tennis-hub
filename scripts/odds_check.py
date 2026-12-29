import urllib.request, base64
for n, u in (("nfl", "https://a.espncdn.com/i/teamlogos/leagues/500/nfl.png"), ("nba", "https://a.espncdn.com/i/teamlogos/leagues/500/nba.png"), ("el", "https://logotyp.us/file/euroleague.svg"), ("el2", "https://cdn.worldvectorlogo.com/logos/euroleague.svg"), ("el3", "https://a.espncdn.com/i/teamlogos/leagues/500/euroleague.png")):
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read(); s = base64.b64encode(b).decode(); print("LOGO", n, len(b))
        for i in range(0, min(len(s), 200000), 3000): print("B64", n, s[i:i + 3000])
    except Exception as e: print("LOGO", n, "failed", e)
