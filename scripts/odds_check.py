import sys, re
sys.path.insert(0, "scripts"); from live import get, templates
for t in ("2021 Atlanta Open – Doubles","2021 MercedesCup – Doubles","2021 Swiss Open Gstaad – Doubles","2024 Queen's Club Championships – Doubles"):
    w=get("https://en.wikipedia.org/w/api.php", action="parse", page=t, prop="wikitext", format="json", formatversion=2, redirects=1)["parse"]["wikitext"]; i=w.rfind("RD4-team"); i=w.rfind("RD4-seed01") if "RD4-seed01" in w else i; print("##",t,w[max(0,i-60):i+900])
