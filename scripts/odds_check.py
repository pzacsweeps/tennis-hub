"""By hand: which bookmakers and markets have prices for the next tennis matches. Prints only names and prices, never the key."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from live import get, safe
key = os.environ.get("ODDS_API_KEY")
if key:
    L = safe(get, "https://api.the-odds-api.com/v4/sports", apiKey=key, all="true") or []
    print("Odds API tennis:", [(s["key"], s["active"]) for s in L if s["group"] == "Tennis"])
    for s in L:
        if s["group"] == "Tennis" and s["active"]:
            for e in (safe(get, f"https://api.the-odds-api.com/v4/sports/{s['key']}/events", apiKey=key) or [])[:40]: print("   ", s["key"], e["commence_time"], e["home_team"], "-", e["away_team"])
S = (safe(get, "https://api.elections.kalshi.com/trade-api/v2/series", category="Sports") or {}).get("series") or []
T = [s for s in S if "ennis" in json.dumps(s.get("tags") or "") or "ennis" in s.get("title", "") or "TP" in s["ticker"][:7] or "UNITEDCUP" in s["ticker"]]
print("Kalshi series", len(S), [(s["ticker"], s["title"]) for s in T][:80])
for s in T:
    d = safe(get, "https://api.elections.kalshi.com/trade-api/v2/markets", series_ticker=s["ticker"], status="open", limit=200) or {}
    m = d.get("markets", [])
    if m: print("  ", s["ticker"], len(m), [(x["event_ticker"], x.get("yes_sub_title"), x.get("yes_bid_dollars"), x.get("yes_ask_dollars")) for x in m[:6]])
for off in (0, 100, 200):
    d = safe(get, "https://gamma-api.polymarket.com/events", tag_slug="tennis", closed="false", limit=100, offset=off) or []
    print("Polymarket", off, len(d))
    for e in d: print("   ", e.get("slug"), "|", e.get("title"), "|", e.get("startTime") or e.get("endDate"), "|", [(m.get("question"), m.get("sportsMarketType"), m.get("line"), m.get("outcomes"), m.get("outcomePrices")) for m in e.get("markets", [])][:3])
    if len(d) < 100: break
