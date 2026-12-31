import urllib.request as U,base64,time
for u in ['p/2026/339/mds','p/2026/339/qs','p/2026/7808/mds','p/2026/7808/qs','p/2027/336/qs','p/2027/7808/qs','p/2027/7808/mds','p/2027/7393/mds','p/2027/2907/mds','p/2026/580/mds','p/2026/580/qs','p/2026/404/mds','p/2026/352/mds','w/2027/800/QS','w/2026/800/MDS','w/2027/1049/QS','w/2027/2096/QS','w/2026/2096/MDS','w/2026/901/MDS','w/2026/901/QS','w/2026/609/MDS']:
    a=u.split('/'); url=(f'https://www.protennislive.com/posting/{a[1]}/{a[2]}/{a[3]}.pdf' if a[0]=='p' else f'https://wtafiles.wtatennis.com/pdf/draws/{a[1]}/{a[2]}/{a[3]}.pdf')
    try:
        r=U.urlopen(U.Request(url,headers={'User-Agent':'tennis-hub (github.com/pzacsweeps/tennis-hub)'}),timeout=25);d=r.read();print('PC',u,r.status,len(d),r.headers.get('last-modified'))
        if len(d)>4000:
            b=base64.b64encode(d).decode()
            for i in range(0,len(b),8000): print('PD',u.replace('/','_'),b[i:i+8000])
    except Exception as e: print('PC',u,type(e).__name__,str(e)[:80])
    time.sleep(1)
