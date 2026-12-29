import urllib.request, base64, io, subprocess, sys
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pillow"]); from PIL import Image
for n, u in (("nfl", "https://a.espncdn.com/i/teamlogos/leagues/500/nfl.png"), ("nba", "https://a.espncdn.com/i/teamlogos/leagues/500/nba.png"), ("el", "https://logotyp.us/file/euroleague.svg"), ("el2", "https://a.espncdn.com/i/leaguelogos/basketball/500/euroleague.png"), ("el3", "https://cdnlogo.com/logos/e/83/euroleague.svg"), ("el4", "https://media-cdn.cortextech.io/euroleague.png")):
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read()
        if b[:4] == b"\x89PNG": im = Image.open(io.BytesIO(b)).convert("RGBA"); im = im.crop(im.getbbox()); im.thumbnail((400, 96)); o = io.BytesIO(); im.save(o, "PNG", optimize=True); b = o.getvalue()
        print("LOGO", n, len(b)); s = base64.b64encode(b).decode(); [print("B64", n, s[i:i + 3000]) for i in range(0, min(len(s), 60000), 3000)]
    except Exception as e: print("LOGO", n, "failed", e)
