#!/usr/bin/env bash
# Morning job: newest results -> ratings -> predictions for the next two days that have games -> lines, picks, grading, page.
set -euo pipefail
W=${WORK:-work}; mkdir -p $W/raw; B=https://github.com/sportsdataverse/sportsdataverse-data/releases/download
get(){ curl -sSLf --retry 4 --retry-delay 5 -o "$W/raw/$2" "$B/espn_mens_college_basketball_$1"; }
get team_boxscores/team_box_2027.parquet team_box_2027.parquet
get schedules/mbb_schedule_2027.parquet sched_2027.parquet
get player_boxscores/player_box_2027.parquet player_box_2027.parquet
get pbp/play_by_play_2027.parquet pbp_2027.parquet
TODAY=${TODAY:-$(TZ=America/Chicago date +%F)}; DAYS=$(for i in 0 1 2 3 4 5 6; do date -d "$TODAY +$i day" +%F; done)
python3 model/prep.py $W/raw $W/raw $W $DAYS
python3 model/features.py $W
python3 model/predict.py $W
python3 job/slate.py $W $DAYS
python3 job/teams.py $W
python3 edge60/live/predict.py $W
python3 job/lines.py $W/finals.json
