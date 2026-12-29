import urllib.request, subprocess, json, csv, io, collections
import sys; subprocess.run([sys.executable,"-m","pip","install","-q","--break-system-packages","--target","/tmp/pp","pypdf"]); sys.path.insert(0,"/tmp/pp"); import pypdf
def g(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"tennis-hub/1.0 (https://github.com/pzacsweeps/tennis-hub)"}),timeout=60) as r: return r.status,r.headers.get("Last-Modified"),r.read()
    except Exception as e: return str(e)[:80],"",b""
for n in ("doubles_numerical_entry","doubles_entry_alpha"):
    s,m,x=g(f"https://www.protennislive.com/posting/ramr/{n}.pdf"); print("##",n,s,m,len(x))
    if x[:4]==b"%PDF":
        R=pypdf.PdfReader(io.BytesIO(x)); print("pages",len(R.pages)); t=R.pages[0].extract_text(); print(t[:900]); print("-- last"); print(R.pages[-1].extract_text()[-300:])
        if n.startswith("doubles_num"): print("-- layout"); print(R.pages[0].extract_text(extraction_mode="layout")[:1500])
H="https://huggingface.co/datasets/Aneeshers/tennis-sackmann-archive/resolve/main/"
s,m,x=g("https://huggingface.co/api/datasets/Aneeshers/tennis-sackmann-archive"); F=[z["rfilename"] for z in json.loads(x)["siblings"] if "slam_" in z["rfilename"] and "doubl" in z["rfilename"]]; print("##F",[f.split("/")[1] for f in F])
for f in ("slam_pointbypoint/2023-usopen-matches-doubles.csv","slam_pointbypoint/2023-usopen-points-doubles.csv","slam_pointbypoint/2021-frenchopen-matches-doubles.csv","slam_pointbypoint/2021-frenchopen-points-doubles.csv"):
    s,m,x=g(H+f); L=list(csv.DictReader(io.StringIO(x.decode("utf8","replace")))); print("##",f,s,len(L)); print({k:v for k,v in (L[5] if L else {}).items()})
    if "matches" in f: print(collections.Counter(r["match_id"].split("-")[-1][:2] for r in L), collections.Counter(bool(r.get("player1")) for r in L))
