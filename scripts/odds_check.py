import urllib.request, re
def g(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent":"tennis-hub/1.0 (https://github.com/pzacsweeps/tennis-hub)"}), timeout=40) as r: return r.status, r.read().decode("utf8","replace")
    except Exception as e: return str(e)[:150], ""
s,t=g("https://results.tennisdata.com/en")
i=t.find("Terms &amp; Conditions"); print("##ctx",t[max(0,i-400):i+60])
for u in sorted(set(re.findall(r'https?://[^"\\ ]*(?:term|legal|privacy)[^"\\ ]*',t,re.I)))[:6]:
    s,x=g(u); v=re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",re.sub(r"<script.*?</script>|<style.*?</style>","",x,flags=re.S))); print("##T",u,s,len(v)); print(v[:9000])
for p in ("faq","about"):
    s,x=g("https://results.tennisdata.com/en/"+p); v=re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",re.sub(r"<script.*?</script>|<style.*?</style>","",x,flags=re.S))); print("##P",p,v[:3500])
