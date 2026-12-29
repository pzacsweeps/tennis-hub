import urllib.request, json, re
def g(u, h={}):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent":"tennis-hub/1.0 (https://github.com/pzacsweeps/tennis-hub)", **h}), timeout=30) as r: return r.status, r.headers.get("content-type"), r.read().decode("utf8","replace")
    except Exception as e: return str(e)[:150], "", ""
for u in ("https://results.tennisdata.com/robots.txt","https://results.tennisdata.com/"):
    a,b,c=g(u); print("##",u,a,b,len(c)); print(re.sub(r"\s+"," ",re.sub(r"<script.*?</script>|<style.*?</style>","",c,flags=re.S))[:2500])
for u in ("https://sports.core.api.espn.com/v2/sports/tennis/leagues/atp/rankings","https://site.api.espn.com/apis/site/v2/sports/tennis/atp/rankings","https://site.web.api.espn.com/apis/site/v2/sports/tennis/atp/rankings?type=doubles"):
    a,b,c=g(u); print("##",u,a,len(c),c[:500])
a,b,c=g("https://huggingface.co/api/datasets/Aneeshers/tennis-sackmann-archive"); 
if c: print("##HF",[s["rfilename"] for s in json.loads(c)["siblings"] if "doubl" in s["rfilename"]])
