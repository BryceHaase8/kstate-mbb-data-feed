# Stock Watch publication comparison • 2026-12-19

Research branch stock-valuation-pilot from e2252d1. Main 65df17c contains verified results through December 18. The Dec 20–24 outcome test is pending. No publication or pricing change.

Run bash research_qa/skill_grades/nil_holdout.sh MAIN_SHA from a trusted research checkout. Fetch current main and use its exact SHA. Requires Git objects for the five input commits in the script, including historical snapshots from other branches. Fetch missing full commit IDs individually if shallow. Environment tested with Python, numpy 2.3.5, pandas 2.2.3, scipy 1.17.0 and scikit-learn 1.8.0. Normal runs stop on a pending or incomplete scan. Use --rehearse only for the old Dec 14–18 window.

The runner reproduces [the original staging sequence](NIL_STAGE.md), checks the fingerprint of 5,292 matched player IDs, teams and three forecasts, and isolates the outcome archive. It requires a subsequent coverage scan, reconciles scheduled IDs and scores with 128 shards, and rejects duplicate player games. A day without games can pass after the scan. This validates published coverage internally, without independently auditing ESPN. Teams without games are excluded. Players missing their team's games get zero credit for those games.

Primary comparison is Spearman rank vs subsequent Game Score per team game for all matched players. Secondary checks include minutes, changed prices, role jumps, school-prior freshmen and provisional players. Report paired school bootstrap intervals conditional on fixed ranks. Compare both candidates with live and each other. Inspect uncertainty and subgroup regressions before recommending a release. This tests production ranking, not dollar accuracy. No automatic deployment.

Rebuild matched the frozen fingerprint. Separate development replay reproduced 173 games, 259 schools, 3,697 players and rank correlations .40872 live, .42404 V5.4 and .42129 V5.5. Nine unit checks passed across test_nil_stage and test_nil_holdout. Current main returned pending as expected. Operational checks are in [NIL_DAILY.md](NIL_DAILY.md).

Next task — run the frozen comparison after Dec 24 coverage closes and report the publication recommendation.
