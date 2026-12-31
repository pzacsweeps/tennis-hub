"""Official draw sheets of both tours (PDF) -> rounds, in the shape live.draws() gives: {round: [(side, side)…]}, side = (name, country, seed, won, sets), "Bye" / "Qualifier", or None."""
import io, re, unicodedata
plain = lambda s: re.sub(r"[^a-z]", "", unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower())
KO = ["F", "SF", "QF", "R16", "R32", "R64", "R128"]
SLOT = re.compile(r"^\s{0,6}(\d{1,3})(?=\s|WC|LL|PR|SE|SR|Q\s|Alt|ALT)(?:\s*(WC|Q|LL|PR|SR|SE|ALT|Alt|A|NG|JE|CO|JR|IR|ITF)(?=\s))?(?:\s{1,8}(\d{1,2})(?=\s))?(.*)$")
NAME = re.compile(r"[^\W\d_][^,\d]*, ?[^\d,]+|[^\W\d_][^,\d]*,|Bye|BYE|Qualifier(?: / ?Lucky Loser)?|QUALIFIER.*")
SHORT = re.compile(r"(?<![^\s])([^\W\d_](?:\.?-?[^\W\d_])?)\. ([^\W\d_][^\d.]*?)(?:\.\.\.|…)?(?=\s{2,}|\s*\d|\s*$)")
SETS = re.compile(r"(?<!\S)((?:\d{2}(?:\(\d+\)|\d{1,2})?|\[?\d+-\d+\]?)(?: (?:\d{2}(?:\(\d+\)|\d{1,2})?))*(?: (?:RET|Ret|ret)\.?)?|W/O|w/o|RET\.?)(?!\S)")


def text(data):
    import pypdf
    return [p.extract_text(extraction_mode="layout") for p in pypdf.PdfReader(io.BytesIO(data)).pages]


def sets(s):
    """'674 762 63' or '67(4) 76(2) 63' as the winner has it -> his sets and the loser's"""
    if re.match("w/o", s, re.I): return ["wo"], ["wo"]
    A, B = [], []
    for x in re.findall(r"(\d)(\d)(?:\((\d+)\)|(\d{1,2}))?(?!\S)", s):
        a, b, t = int(x[0]), int(x[1]), x[2] or x[3]; t = int(t) if t else None; A.append((a, t, False)); B.append((b, t, False))
    if re.search("ret", s, re.I) and B: B[-1] = B[-1][:2] + (True,)
    return A, B


def parse(pages):
    S, T, G, n0 = {}, [], [], 0
    for page in pages:
        L = [x for x in page.split("\n") if x.strip()]; want = None; last = None; first = None
        for x in L:
            if re.search(r"Round of \d+|Qualifying Round 1|^\s+Q1\s+Q2|^\s+Round \d|Last Direct|Seeded [Pp]layers", x) and S: break
            m = SLOT.match(x); at = 0; expect = first is None or m and int(m[1]) == last + 1
            if m and expect and (first is not None or int(m[1]) == (max(S) + 1 if S else 1)):
                k = int(m[1]); first = first or k; last = k; rest, at = m[4], m.start(4); p = re.match(r"\s*(.*?)(?=\s{2,}|$)", rest); nm = p[1]; cc = None; end = p.end()
                c = re.match(r"(.*?)\s([A-Z]{3})$", nm)
                if c and "," in nm: nm, cc = c[1], c[2]
                elif NAME.fullmatch(nm):
                    q = re.match(r"\s+([A-Z]{3})(?!\S)", rest[end:])
                    if q: cc = q[1]; end += q.end()
                ok = bool(NAME.fullmatch(nm)); S[k] = dict(nm=nm if ok else None, cc=cc, sd=m[3] or m[2], e=m[2]); want = None if ok else k; end = end if ok else 0
                if not ok:
                    q = re.match(r"\s+([A-Z]{3})(?!\S)", rest)
                    if q: S[k]["cc"] = q[1]; end = q.end()
                x = " " * (at + end) + rest[end:]
            elif want:                                          # the name of a qualifier can stand on the next line
                p = re.match(r"\s*([^\W\d_][^,\d]*, ?[^\d]+?)(?=\s{2,}|$)", x)
                if p and p.start(1) < 30: S[want]["nm"] = p[1]; want = None; x = " " * p.end() + x[p.end():]
            if not S: continue
            for q in SHORT.finditer(x): T.append((n0, last or 1, q.start(), q[1], q[2].strip()))
            y = SHORT.sub(lambda q: " " * len(q[0]), x)
            for q in SETS.finditer(y): G.append((n0, q.start(1), q[1]))
            n0 += 1
    n = len(S)
    if n < 4 or sorted(S) != list(range(1, n + 1)): return None
    if any(S[k]["nm"] is None and not S[k]["e"] and sum(v["nm"] is None for v in S.values()) > n / 2 for k in S): return None
    title = " ".join(pages[0].split("\n")[:12]); qual = bool(re.search("qualif", " ".join(x for x in pages[0].split("\n")[:14] if not SLOT.match(x)), re.I)); R = 2
    if not qual:
        if n & (n - 1): return None
        R = n.bit_length() - 1
    elif n % 8 and n % 4: return None
    for k, v in S.items():
        v["bye"] = (v["nm"] or "").lower() == "bye"; v["q"] = not v["nm"] or v["nm"].lower().startswith("qualifier"); v["w"] = []
        if not v["bye"] and not v["q"]: a, _, b = v["nm"].partition(","); v["s"] = plain(a); v["g"] = plain(b)[:1]; b = b.strip(); v["name"] = (b + " " + " ".join(w if w.isupper() is False else w.title() for w in a.strip().split())).strip()
    for ln, at, x, g, s in T:                                    # every time a name comes back on the right he has won a round
        s = plain(s); C = [k for k, v in S.items() if v.get("s") and v["g"] in ("", plain(g)[:1]) and v["s"].startswith(s) and abs(k - at) <= 2 ** R / 2 + 1]
        if len(C) > 1: C = [k for k in C if S[k]["s"] == s] or C
        if len(C) == 1: S[C[0]]["w"].append((x, ln))
    out = {}; alive = {k: k for k in S}; cur = list(range(1, n + 1))
    names = [f"Q{i + 1}" for i in range(R)] if qual else KO[:R][::-1]
    for r in range(R):
        L, nxt = [], []
        for i in range(0, len(cur), 2):
            P = [cur[i], cur[i + 1]]; W = [k for k in P if k and len(set(x for x, _ in S[k]["w"])) > r]; w = go = W[0] if len(W) == 1 else None; A = B = []
            if w:
                x, ln = sorted(S[w]["w"])[r]; g = [z for z in G if 0 < z[0] - ln <= 4 and abs(z[1] - x) <= 9]; g = min(g, key=lambda z: (z[0], abs(z[1] - x)), default=None)
                o = P[1 - P.index(w)]; go = w
                if g: A, B = sets(g[2])
                if not o or S[o]["bye"]: pass
                elif not A: w = None                              # through, but no score yet
            side = lambda k: None if not k else "Bye" if S[k]["bye"] else "Qualifier" if S[k]["q"] else (S[k]["name"], S[k]["cc"], S[k]["sd"], k == w, A if k == w else B if w else [])
            if P[0] and P[1] and S[P[0]]["bye"] != S[P[1]]["bye"]: nxt.append(P[0] if S[P[1]]["bye"] else P[1])
            else: nxt.append(go)
            L.append((side(P[0]), side(P[1])))
        out[names[r]] = L; cur = nxt
    return qual, out


if __name__ == "__main__":
    import sys
    for f in sys.argv[1:]:
        r = parse(text(open(f, "rb").read())); print("==", f, r and r[0])
        for k, L in (r[1] if r else {}).items():
            print(k, len(L), sum(1 for x, y in L if isinstance(x, tuple) and isinstance(y, tuple)), "played", sum(1 for x, y in L if isinstance(x, tuple) and isinstance(y, tuple) and (x[3] or y[3])))
