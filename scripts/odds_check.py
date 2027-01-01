import urllib.request as U,re,time,json
def q(u):
    try:
        r=U.urlopen(U.Request(u,headers={'User-Agent':'tennis-hub (github.com/pzacsweeps/tennis-hub)'}),timeout=30);d=r.read().decode('utf8','replace');print('PE',r.status,len(d),r.geturl());return d
    except Exception as e: print('PE',u,type(e).__name__,str(e)[:90])
d=q('https://www.wtatennis.com/robots.txt'); print('PE robots',(d or '')[:900].replace('\n','~'))
for u in ['https://www.wtatennis.com/tournaments/800/brisbane/2027/player-list','https://www.wtatennis.com/tournaments/800/brisbane/2027','https://api.wtatennis.com/tennis/tournaments/800/2027/players','https://api.wtatennis.com/tennis/tournaments/800/2027']:
    time.sleep(3); d=q(u)
    if d:
        print('PE  names',[n for n in ('Sabalenka','Rybakina','Begu','Keys','Kalinskaya') if n in d],'links',sorted(set(re.findall(r'/tournaments/800/[^"\'? ]+',d)))[:15])
        i=d.lower().find('player-list'); print('PE  txt',re.sub(r'\s+',' ',d[:500] if 'api.' in u else d[max(0,i-200):i+700]))
