import urllib.request, csv, io, collections
H="https://huggingface.co/datasets/Aneeshers/tennis-sackmann-archive/resolve/main/slam_pointbypoint/"
for f,mid in (("2019-usopen","3101"),("2021-frenchopen","MD101"),("2020-ausopen",None),("2021-wimbledon",None),("2023-usopen","3101")):
    L=list(csv.DictReader(io.StringIO(urllib.request.urlopen(H+f+"-points-doubles.csv",timeout=60).read().decode("utf8","replace")))); print("##",f,len(L),collections.Counter(r["PointServer"] for r in L),collections.Counter(r["ServeIndicator"] for r in L),collections.Counter(r["PointWinner"] for r in L))
    m=mid and f"{f}-{mid}" or L[0]["match_id"]; g=collections.OrderedDict()
    for r in L:
        if r["match_id"]==m: g.setdefault((r["SetNo"],r["GameNo"]),[]).append(r)
    print(m,[(k,"".join(r["PointServer"] for r in v),"".join(r["PointWinner"] for r in v),v[-1]["P1GamesWon"]+"-"+v[-1]["P2GamesWon"]) for k,v in list(g.items())[:12]])
