import urllib.request, re
def g(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent":"tennis-hub/1.0 (https://github.com/pzacsweeps/tennis-hub)"}), timeout=40) as r: return r.status, r.read()
    except Exception as e: return str(e)[:100], b""
s,x=g("https://results.tennisdata.com/en/terms-and-conditions"); v=re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",re.sub(r"<script.*?</script>|<style.*?</style>","",x.decode("utf8","replace"),flags=re.S))); print("##TC",s,len(v)); print(v[:9000])
