import urllib.request, csv, io, collections
H="https://huggingface.co/datasets/Aneeshers/tennis-sackmann-archive/resolve/main/slam_pointbypoint/"
for f in ("2019-usopen","2023-usopen","2021-wimbledon"):
    rd=lambda k:list(csv.DictReader(io.StringIO(urllib.request.urlopen(H+f+f"-{k}-doubles.csv",timeout=60).read().decode("utf8","replace"))))
    L=[r for r in rd("points") if r["PointWinner"] in ("1","2")]; print("##",f,collections.Counter(r["ServeNumber"] for r in L)); c=collections.defaultdict(collections.Counter)
    for r in L: c[r["match_id"]][r["ServeNumber"]]+=1
    print([(k[-4:],dict(v)) for k,v in c.items()][:14]); z=[r for r in L if r["ServeNumber"] not in("1","2")][:6]
    for r in z: print({k:v for k,v in r.items() if v not in("","0","0.000")})
    print("no partner",sum(not m.get("partner1") for m in rd("matches")))
