import urllib.request
for n in ("doubles_entry_numerical","doubles_entry_numeric","double_entry_numerical","doubles_entry","doubles_individual_numerical","individual_doubles_numerical","doubles_entry_ranking","doubles_entry_alpha","current_race_doubles","doubles_race"):
    try:
        with urllib.request.urlopen(urllib.request.Request(f"https://www.protennislive.com/posting/ramr/{n}.pdf",headers={"User-Agent":"tennis-hub/1.0 (https://github.com/pzacsweeps/tennis-hub)"}),timeout=20) as r: print("##",n,r.status,r.headers.get("Last-Modified"))
    except Exception as e: print("##",n,str(e)[:60])
