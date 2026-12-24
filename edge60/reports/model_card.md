# Model card: EDGE60-1.0.0

**Purpose:** research and paper testing. Not betting advice.

**How it works:** opponent-adjusted team ratings, player value, form, travel and rest feed a regularized model that predicts only how far the market will miss. No signal means it agrees with the market.

**Champion:** none. No model is independently validated.

**Challengers in the live paper test:** EDGE-S2 and EDGE-T2 (promising), plus EDGE-S1, T1, M1 and M2 for comparison. Rules are frozen in `live/locked_rules.json`.

**Promotion rule:** at least 300 live picks, positive ROI with a 95% range above zero, and positive closing line value.

**Training:** all games since November 2020 before the season being predicted. **Eligible odds:** -150 to +200.

**Known limits:** see `research_report.md`. Per-model records, hyperparameters and features are in `registry/`.
