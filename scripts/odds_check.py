import urllib.request, re, subprocess
def g(u, n=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent":"tennis-hub/1.0 (https://github.com/pzacsweeps/tennis-hub)"}), timeout=40) as r: return r.status, dict(r.headers).get("Last-Modified"), r.headers.get("content-type"), r.read()
    except Exception as e: return str(e)[:150], "", "", b""
a=g("https://www.protennislive.com/robots.txt"); print("##robots ptl",a[0],a[2],a[3][:600])
for n in ("singles_entry_numerical","doubles_entry_numerical","doubles_numerical","doubles_entry_alphabetical"):
    a=g(f"https://www.protennislive.com/posting/ramr/{n}.pdf"); print("##",n,a[0],a[1],a[2],len(a[3]))
    if n.startswith("doubles") and a[3][:4]==b"%PDF":
        open("/tmp/d.pdf","wb").write(a[3]); subprocess.run("pip install -q pypdf --break-system-packages",shell=True); import pypdf; R=pypdf.PdfReader("/tmp/d.pdf"); print(len(R.pages)); print(R.pages[0].extract_text()[:1500]); print("....",R.pages[-1].extract_text()[-700:]); break
a=g("https://results.tennisdata.com/en"); t=a[3].decode("utf8","replace")
print("##tdi links",sorted({re.sub(r"\d+","N",x) for x in re.findall(r'href="([^"]+)"',t)})[:60]); v=re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",re.sub(r"<script.*?</script>","",t,flags=re.S))); print(len(v),v[:900]); print("...",v[-1200:])
print([v[max(0,m.start()-100):m.start()+150] for m in re.finditer(r"terms|copyright|©|personal use|licen",v,re.I)][:8])
