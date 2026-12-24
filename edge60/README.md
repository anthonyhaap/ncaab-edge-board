# EDGE60

NCAA Division I men's basketball market research. Everything is hypothetical; nothing here is betting advice. Start with `reports/research_report.md`.

## Run it

```
pip install -r edge60/requirements.txt
./run_daily.sh               # builds work/ with current results
./edge60/run_research.sh     # rebuilds every report, about 10 minutes
python3 -m pytest edge60/tests
```

## Layout

| Folder | What it holds |
|---|---|
| `ingest/` | ESPN odds collector (`edge60-odds` workflow) |
| `data/` | raw odds, untouched; processed odds; generated tables are not committed |
| `process/`, `validate.py` | cleaning and integrity checks |
| `features/` | pregame features; ratings come from `../model/` |
| `models/` | competing learners |
| `research/` | market pattern tests |
| `backtest/` | walk-forward, pricing, robustness, simulation |
| `live/` | frozen rules and the pre-tip paper test |
| `registry/` | one record per model version |
| `reports/` | all results, including failures |

The `daily` and `lines` workflows log EDGE60 picks before tipoff to `../data/edge60_log.json`. A pick is logged once, at the price on offer, and never changed.
