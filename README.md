# Tennis Hub

ATP, WTA and Challenger schedule, rankings, head to head and player records.

Site: https://pzacsweeps.github.io/tennis-hub/

`.github/workflows/tick.yml` rebuilds the data and deploys the site. cron-job.org starts it every 15 minutes and `scripts/auto.py` decides whether an update is due.
Optional secret: `ODDS_API_KEY` (the-odds-api.com).
