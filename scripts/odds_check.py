import sys, os, re, json, time, html, csv, io, urllib.request, collections
sys.path.insert(0, "scripts"); from live import get, safe, plain
def text(u, n=0):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (compatible; tennis-hub/1.0; +https://github.com/pzacsweeps/tennis-hub)"}), timeout=30); return r.read().decode("utf8", "replace")
R = []
for pg in range(3): R += get("https://api.wtatennis.com/tennis/players/ranked", page=pg, pageSize=100, type="rankSingles", sort="asc", metric="SINGLES"); time.sleep(.5)
want = ("Tatiana Prozorova", "Laura Samson", "Lisa Pigato", "Joanna Garland", "Tyra Caterina Grant", "Julia Grabher", "Anna Blinkova", "McCartney Kessler", "Elena Rybakina")
for x in R:
    p = x["player"]
    if any(set(plain(w).split()) <= set(plain(p["fullName"]).split()) or plain(w).split()[-1] == plain(p["lastName"]) for w in want):
        try: t = text(f"https://www.wtatennis.com/players/{p['id']}/{plain(p['fullName']).replace(' ', '-')}")
        except Exception as e: print(p["fullName"], e); time.sleep(5); continue
        print(p["fullName"], re.findall(r'info-title">([^<]*)</h2>\s*<span[^>]*>([^<]*)<', t), sorted(set(re.findall(r"[^<>\"]{0,40}(?:backhand|Backhand|two-handed|Two-Handed|one-handed)[^<>\"]{0,60}", t)))[:5]); time.sleep(4)
x = urllib.request.urlopen("https://raw.githubusercontent.com/Tennismylife/TML-Database/master/ATP_Database.csv", timeout=60).read().decode("latin-1"); print(x[:600]); D = list(csv.DictReader(io.StringIO(x)))
for q in D:
    if any(w in q.get("player", "") + q.get("atpname", "") for w in ("Kouame", "Alcala Gurri", "Dietrich", "Balshaw", "Feldbausch", "Dellavedova")): print(q)
x = urllib.request.urlopen(urllib.request.Request("https://stats.tennismylife.org/data/2026_challenger.csv", headers={"User-Agent": "tennis-hub/1.0"}), timeout=60).read().decode("utf8", "replace"); print(len(x), x[:900]); 
# speed of the match feed
b = get("https://api.wtatennis.com/tennis/tournaments/806/2026/matches", states="C")["matches"]; t0 = time.time(); n = 0
for m in b[:60]:
    try: get(f"https://api.wtatennis.com/tennis/tournaments/806/2026/matches/{m['MatchID']}/stats"); n += 1
    except Exception as e: print("stats", n, e); break
    time.sleep(.5)
print("60 stats in", time.time() - t0)
for y, i in ((2016, 806), (2021, 806), (2012, 609), (2026, 903), (2026, 904), (2026, 1049)):
    r = safe(get, f"https://api.wtatennis.com/tennis/tournaments/{i}/{y}/matches", states="C"); r and print(y, i, len(r["matches"]), collections.Counter(m["DrawMatchType"] + m["DrawLevelType"] for m in r["matches"]))
r = get("https://api.wtatennis.com/tennis/tournaments/", page=0, pageSize=100, excludeLevels="ITF", **{"from": "2027-01-01", "to": "2027-01-20"}); print([(q["tournamentGroup"]["id"], q["title"], q["startDate"], q.get("status")) for q in r["content"]])
r = safe(get, "https://api.wtatennis.com/tennis/tournaments/", page=0, pageSize=3, excludeLevels="ITF", **{"from": "2019-01-01", "to": "2019-12-31"}); print(r and r["pageInfo"])
