# EDGE60 research report

Version EDGE60-1.0.0. All results are hypothetical one-unit bets at recorded odds. No money was bet.

## Conclusion

**No independently validated edge yet.** Two rules are promising: spread underdogs (EDGE-S2) and unders (EDGE-T2), both only at the opening line. They need a live paper test before anyone should believe them.

- After development (2025-26 and 2026-27) the two together went 644-450 (58.9%), ROI +12.4%. The pair was singled out **after** seeing those results, so this number is flattered.
- This season alone they are 163-138 (54.1%), ROI +3.5%, range -7.0% to +14.8%. That is inconclusive.
- All six opening-line rules together are losing this season: 1399 bets, ROI -2.1%.
- At the closing line, nothing with an adequate sample made money after development.
- None of the 88 simple market patterns survived.

## Data

34,592 games from 2020-21 on were modeled (39,919 collected, including 2019-20). 34,087 have a closing spread and 19,264 an opening spread. Openers exist only from 2023-24. Betting every eligible side with no model loses about 4.5%, which is the sportsbook's cut.

Sources: SportsDataverse box scores, schedules and play-by-play; ESPN's public odds endpoint (DraftKings, except ESPN BET for 2024-25). In-game feeds and prediction sites were excluded. 36 of 39,919 odds lookups failed. Bart Torvik, NCAA and other archives were not needed once ESPN coverage proved near complete, and were not tested. ESPN gives no timestamps for opening or closing numbers.

## Opening-line models

| Model | Learner | Min EV | Development | 2025-26 | 2026-27 | After development (95% range) | Status |
|---|---|---|---|---|---|---|---|
| EDGE-M1 | E_logistic | 2% | +12.8% (n=449) | -0.4% (n=242) | -3.5% (n=80) | -1.2% (-10.7% to +8.9%), n=322 | Rejected |
| EDGE-M2 | C_matchup | 7% | +6.1% (n=409) | +12.8% (n=164) | +20.0% (n=42) | +14.3% (-0.3% to +29.9%), n=206 | Insufficient data |
| EDGE-S1 | E_ridge | 3% | +11.4% (n=1739) | +3.4% (n=1097) | -6.0% (n=614) | +0.0% (-4.3% to +4.2%), n=1711 | Inconclusive |
| EDGE-S2 | C_matchup | 5% | +8.0% (n=687) | +16.0% (n=256) | +7.0% (n=73) | +14.0% (+4.9% to +23.1%), n=329 | Promising |
| EDGE-T1 | E_ridge | 2% | +4.7% (n=2731) | +4.9% (n=954) | -2.3% (n=362) | +2.9% (-2.5% to +8.2%), n=1316 | Inconclusive |
| EDGE-T2 | E_logistic | 5% | +6.9% (n=499) | +15.6% (n=537) | +2.3% (n=228) | +11.7% (+5.3% to +18.3%), n=765 | Promising |

## Closing-line models

| Model | Learner | Min EV | Development | 2025-26 | 2026-27 | After development (95% range) | Status |
|---|---|---|---|---|---|---|---|
| EDGE-M1 | E_logistic | 3% | +3.3% (n=522) | -2.4% (n=146) | -7.8% (n=43) | -3.6% (-17.6% to +10.3%), n=189 | Insufficient data |
| EDGE-M2 | E_logistic | 7% | +6.2% (n=896) | +10.7% (n=204) | +25.9% (n=52) | +13.8% (-4.1% to +30.8%), n=256 | Insufficient data |
| EDGE-S1 | E_logistic | 5% | +8.2% (n=1330) | -4.5% (n=443) | -16.8% (n=138) | -7.4% (-15.2% to +0.2%), n=581 | Rejected |
| EDGE-S2 | C_matchup | 5% | +7.1% (n=1135) | +12.3% (n=161) | +22.0% (n=33) | +14.0% (+0.4% to +26.8%), n=194 | Insufficient data |
| EDGE-T1 | E_logistic | 3% | +6.1% (n=1595) | +6.4% (n=176) | +16.4% (n=59) | +8.9% (-4.6% to +21.6%), n=235 | Insufficient data |
| EDGE-T2 | E_gradient_boosting | 5% | +10.1% (n=313) | n/a (n=0) | n/a (n=0) | n/a (n/a to n/a), n=0 | Insufficient data |

Learner and minimum EV were chosen on development seasons only, from nine learners and five thresholds. Every other combination is in `all_models_all_thresholds.csv`.

## Attempts to break the promising rules

| Test (after development) | EDGE-S2 | EDGE-T2 |
|---|---|---|
| after development | +14.0% | +11.7% |
| both teams rested 2+ days | +14.6% | +13.4% |
| number 0.5 worse than opener | +11.3% | +9.4% |
| number 1.0 worse than opener | +8.2% | +6.9% |
| same picks bet at the closing line | +7.4% | +3.6% |

Scrambling the model's opinions across games lost about 4% to 6% on average. The real totals model beat all 200 scrambles.

## Patterns

88 pre-listed patterns were bet at recorded closing prices: found on 2020-21 to 2022-23, confirmed on 2023-24 to 2025-26. 1 made money in discovery and it lost in confirmation. Rejected ideas include home underdogs, double-digit underdogs, rest edges, rebounding and turnover mismatches, hot and cold teams, pace, and neutral sites. Full list: `market_discovery_report.csv`.

## Simulation

10,000 draws per game. The 80% ranges held 81.9% (margin) and 80.9% (total) in 2025-26, 77.6% (margin) and 81.3% (total) in 2026-27. Independent possessions overstate margin spread, so deviations are rescaled using 2022-23 to 2024-25 games.

## Limitations

- **No untouched holdout.** 2025-26 and 2026-27 spreads were looked at in earlier work on this project, and earlier feature choices used 2022-23 to 2025-26 results. Only games after December 23, 2026 are truly unseen.
- **Openers are hard to get.** They can move within minutes and carry low limits. The recorded opener may not have been available in size, or at all.
- **Many comparisons.** 2,277 experiment rows are logged, including failures. Some good-looking results are luck.
- **Injury news is missing.** Player absences are seen only after a missed game.
- **Style features** were standardized over the full data set, a small use of future averages.
- **Season drift.** Results this season are weaker than last.
