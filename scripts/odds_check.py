import urllib.request as U,re,html,time
def q(u):
    try:
        r=U.urlopen(U.Request(u,headers={'User-Agent':'tennis-hub (github.com/pzacsweeps/tennis-hub)'}),timeout=30);d=r.read().decode('utf8','replace');print('LU',r.status,len(d),u[:150]);return d
    except Exception as e: print('LU',u[:150],type(e).__name__,str(e)[:80]); return ''
    finally: time.sleep(4)
T=lambda b: re.sub(r'(\s*~\s*)+','~',re.sub(r'[ \t\r]+',' ',html.unescape(re.sub(r'<[^>]+>','~',re.sub(r'(?s)<(script|style).*?</\1>',' ',b))).replace('\n','~')))
for u in ('https://www.livetennis.it/post/477982/atp-250-brisbane-e-hong-kong-la-situazione-aggiornata-md-e-qualificazioni/','https://www.livetennis.it/post/477984/challenger-bengaluru-canberra-noumea-los-angeles-cile-e-nottingham-la-situazione-aggiornata-md-e-qualificazioni/','https://www.livetennis.it/post/477659/atp-250-adelaide-e-auckland-entry-list-md-tre-azzurri-in-tabellone/'):
    d=q(u); i=d.find('</h1>'); i=i if i>0 else d.find('<body'); t=T(d[i:]); print('LU TXT',t[:7000])
    j=d.find('Alternat'); print('LU HTML',d[max(0,j-1200):j+500].replace('\n','~'))
d=q('https://www.livetennis.it/'); i=d.find('Entry List'); 
L=re.findall(r'href="(https?://www.livetennis.it/post/[^"]+)"[^>]*>([^<]{5,140})',d); print('LU HOME',[(a[27:110],html.unescape(b)) for a,b in L if re.search('entry|situazione|Md|Challenger|ATP 250|ATP 500',b)][:40]); k=[m.start() for m in re.finditer('Entry List',d)]; print('LU SEC',[T(d[x:x+900])[:500] for x in k[:4]])
for u in ('https://www.livetennis.it/tag/entry-list/','https://www.livetennis.it/site/entry-list/'):
    d=q(u); print('LU TAG',[(a[27:60],html.unescape(b)) for a,b in re.findall(r'href="(https?://www.livetennis.it/post/[^"]+)"[^>]*>([^<]{5,160})',d)][:20])
for k in re.findall(r'href="([^"]*(?:termini|condizioni|privacy|disclaimer|copyright|contatti)[^"]*)"',d)[:5]: print('LU TERM',k)
