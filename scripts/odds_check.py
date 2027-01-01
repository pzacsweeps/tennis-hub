import urllib.request as U
for u in ('https://site.api.espn.com/apis/site/v2/sports/tennis/wta/scoreboard?dates=20270101','https://en.wikipedia.org/w/api.php?format=json&formatversion=2&origin=*&action=parse&prop=wikitext&page=2027%20United%20Cup'):
    r=U.urlopen(U.Request(u,headers={'User-Agent':'Mozilla/5.0','Origin':'https://pzacsweeps.github.io'}),timeout=30);print('CO',u[:60],r.headers.get('access-control-allow-origin'),r.headers.get('cache-control'),len(r.read()))
