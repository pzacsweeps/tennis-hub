"""What is due? Eight updates a day while a tournament is on or starts within six days (prices are out by then), and one in the hour before a tournament's first match.
state/done.json remembers what has run, state/first.json the first match times found by live.py."""
import datetime as dt, json, os, sys
from zoneinfo import ZoneInfo
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); J = lambda p, d: json.load(open(os.path.join(ROOT, p))) if os.path.exists(os.path.join(ROOT, p)) else d
SLOTS = (1, 4, 7, 10, 13, 16, 19, 22)                                              # UTC hours


def due(now, cal, done, first):
    today, soon = now.date().isoformat(), (now.date() + dt.timedelta(6)).isoformat()
    if any(s <= soon and e >= today for _, s, e, _ in cal):
        h = [x for x in SLOTS if x <= now.hour]
        if h and f"{today}T{h[-1]:02d}" not in done: return f"{today}T{h[-1]:02d}"
    for k, s, e, tz in cal:
        if f"start {k}" in done or abs((dt.date.fromisoformat(s) - now.date()).days) > 2: continue
        t = dt.datetime.fromisoformat(first[k].replace("Z", "+00:00")) if k in first else dt.datetime.fromisoformat(s + "T11:00").replace(tzinfo=ZoneInfo(tz or "UTC"))
        if dt.timedelta(0) <= t - now <= dt.timedelta(minutes=60): return f"start {k}"
    return None


if __name__ == "__main__":
    now = dt.datetime.fromisoformat(os.environ["NOW"]) if os.environ.get("NOW") else dt.datetime.now(dt.timezone.utc); done = J("state/done.json", [])
    if len(sys.argv) > 2:                                        # --mark <what>
        if sys.argv[2].startswith("news"): sys.exit()
        os.makedirs(os.path.join(ROOT, "state"), exist_ok=True); json.dump((done + [sys.argv[2]])[-80:], open(os.path.join(ROOT, "state/done.json"), "w")); sys.exit()
    d = due(now, J("state/calendar.json", []), done, J("state/first.json", {}).get("first", {})); print("due:", d)
    if os.environ.get("GITHUB_OUTPUT"): open(os.environ["GITHUB_OUTPUT"], "a").write(f"due={d or ''}\n")
