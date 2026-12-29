import sys, re
sys.path.insert(0, "scripts"); from live import get, templates
A = "https://en.wikipedia.org/w/api.php"
def page(t): return get(A, action="parse", page=t, prop="wikitext", format="json", formatversion=2, redirects=1)["parse"]["wikitext"]
w = page("2021 ATP Tour")
i = w.find("oubles|Doubles]]"); print(w[max(0,i-1500):i+1200]); print("N", len(re.findall(r"\[\[(2021[^\]|]*oubles)", w)))
for t in re.findall(r"\[\[(2021[^\]|]*oubles)", w)[4:6]:
    x = page(t); b = [z for z in templates(x)]; print(t, [(z[0], z[2]) for z in b]); print(b[-1][1][:1800])
