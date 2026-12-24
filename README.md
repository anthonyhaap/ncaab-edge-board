# NCAAB Edge Board

Research tool. The model has not beaten the spread; do not treat its picks as betting advice.

- `daily` (about 9:17 AM Central): pulls results, reruns the model, grades picks, captures lines, rebuilds `site/index.html`.
- `lines` (hourly, late morning to about 9:41 PM Central): captures DraftKings lines from ESPN, logs each pick once before tipoff, keeps the last line as the close.
- Every line seen is kept in `data/snapshots/`. Picks and results are in `data/picks_log.json`.
- ESPN's college injury feed is saved whenever it has entries. It may be empty.
- Run either job by hand from the Actions tab. Times shift an hour later when daylight saving starts.
- The season is fixed to 2026-27 (file year 2027). It needs a new history file next fall.
