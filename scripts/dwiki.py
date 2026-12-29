"""Men's doubles draws from Wikipedia, for the seasons where ESPN has gaps -> state/dbl_wiki.json:
{page title: [year, first Monday "MM-DD", place, [[round, [[name, country] x2] winners, losers, score, 0|"ret"|"w/o"], …]]}. By hand: python3 scripts/dwiki.py 2020 2025"""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from live import get, safe, templates, ST
KO = ["F", "SF", "QF", "R16", "R32", "R64", "R128"]; MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(); F = os.path.join(ST, "dbl_wiki.json"); OUT = json.load(open(F)) if os.path.exists(F) else {}
def page(t): return get("https://en.wikipedia.org/w/api.php", action="parse", page=t, prop="wikitext", format="json", formatversion=2, redirects=1)["parse"]["wikitext"]


def rounds(size, block):
    f = dict((a, b.strip()) for a, b in re.findall(r"\|\s*(RD\d+-(?:team|score)[\d-]+)\s*=(.*?)(?=\n\s*\||\|\s*RD\d+-|\n\}\}|\}\}\s*$)", block, re.S)); out = []; n, r = size, 1
    while n >= 2:
        L = []
        for i in range(1, n + 1):
            g = lambda k, suf="": next((f[x] for x in (f"RD{r}-{k}{i:02d}{suf}", f"RD{r}-{k}{i}{suf}") if x in f), "")
            t = g("team"); who = [[re.sub(r"\s*\(.*?\)", "", nm), c] for c, nm in re.findall(r"\{\{flag\s?icon\|([^|}]+)[^}]*\}\}\s*(?:'')?\[\[([^\]|]+)", t)]
            L.append((who, "'''" in t, [re.sub(r"'''|&nbsp;|<.?small>", "", g("score", f"-{s}")).strip() for s in (1, 2, 3, 4, 5)]) if len(who) == 2 else None)
        out.append([(L[j], L[j + 1]) for j in range(0, n, 2)]); n //= 2; r += 1
    return out


def rows(txt):
    B = [(s, rounds(s, b)) for s, b, h in templates(txt) if not re.search("qualif", h, re.I)]; R = {}
    fin = [x for x in B if x[0] in (2, 4, 8)][:1] if len(B) > 1 else []; secs = [x for x in B if x not in fin]; base = {1: 0, 2: 1, 4: 2, 8: 3}.get(len(secs))
    if base is not None and len({x[0] for x in secs}) == 1:
        n = len(secs[0][1])
        for i in range(n): R[KO[base + n - 1 - i]] = [m for s in secs for m in s[1][i]]
    for s, rs in fin:
        for i, r in enumerate(rs): R.setdefault(KO[len(rs) - 1 - i], r)
    out = []
    for r, L in R.items():
        for x, y in L:
            if not x or not y: continue
            if x[1] == y[1]:                                       # no winner in bold: count the sets
                z = [(int(re.match(r"\[?(\d+)", a)[1]), int(re.match(r"\[?(\d+)", b)[1])) for a, b in zip(x[2], y[2]) if re.match(r"\[?\d", a) and re.match(r"\[?\d", b)]; n = sum((p > q) - (p < q) for p, q in z)
                if not n: continue
                x = (x[0], n > 0, x[2])
            w, l = (x, y) if x[1] else (y, x); S, note = [], 0
            for a, b in zip(w[2], l[2]):
                if "w/o" in (a + b).lower(): note = "w/o"; break
                p, q = (re.match(r"\[?(\d+)(?:<sup>\[?(\d+))?", v) for v in (a, b))
                if not p or not q: break
                S.append(f"[{p[1]}-{q[1]}]" if len(S) == 2 and max(int(p[1]), int(q[1])) >= 10 else f"{p[1]}-{q[1]}" + (f"({min(int(p[2]), int(q[2]))})" if p[2] and q[2] else ""))
                if "r" in re.sub(r"<.*?>", "", a + b).lower(): note = "ret"
            if S or note: out.append([r, w[0], l[0], " ".join(S), note])
    return out


for y in range(int(sys.argv[1]), int(sys.argv[2]) + 1):
    w = page(f"{y} ATP Tour"); wk = ""; n = 0
    for part in re.split(r"\n\|-", w):
        d = re.search(r"\|\s*(\d{1,2}) (" + "|".join(MON) + r")\b", part[:160])
        if d: wk = "%02d-%02d" % (MON.index(d[2]) + 1, int(d[1]))
        for t in re.findall(rf"\[\[({y}[^\]|]*? – (?:Men's doubles|Doubles))\|", part):
            if t in OUT and any(m[0] == "F" for m in OUT[t][3]): continue
            i = part.index(t); place = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", part[max(0, i - 700):i]); place = re.sub(r"<[^>]*>|\{\{.*?\}\}|style=\S+|\s+", " ", place)[:200]; x = safe(page, t); q = rows(x) if x else []
            if q: OUT[t] = [y, wk, place, q]; n += 1
            print(y, wk, t, len(q), sum(m[0] == "F" for m in q), flush=True)
    json.dump(OUT, open(F, "w"), separators=(",", ":"), ensure_ascii=False)
print("draws", len(OUT))
