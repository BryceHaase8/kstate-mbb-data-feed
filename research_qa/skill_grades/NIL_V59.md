# Stock Watch V5.9 | Uncapped daily replay
Dec 20, 2026 · stock-valuation-pilot · base 6dae584 · offline only. V5.5 and frozen validation unchanged.

Use the V5.8 market estimate in full when a previously unseen positive-minute game ID arrives. No daily change limit or national redistribution. Existing $20k–$20M absolute bounds remain. Initialize once, preserve seen IDs across missing rows and keep inactive or protected records at upstream prices. Corrections to previously seen IDs wait for another appearance. Late backfills with new IDs count as appearances.

## Five archived snapshots issued Dec 16–20
3,589 updates after appearances and 14,707 eligible holds with zero price changes on holds. Counts are player-days. Excludes initial repricing and upstream overrides. Tested the same game logs with two historical training cutoffs.

|Absolute daily change|Moving cutoff|Fixed Dec 16, 2025|
|---|---:|---:|
|Median|$13,716|$12,364|
|95th percentile|$211,055|$173,401|
|Above $500k|19|6|
|Largest increase|$550,844|$575,807|
|Largest decline|$750,326|$579,105|
|Final aggregate vs legacy feed|−9.34%|−8.24%|

Prefer a fixed training sample within this short window. Both refresh team, matchup and player inputs. A 32-point, seven-assist performance coincided with a $709,209 drop using daily refits and a $189,217 drop using fixed training. The fixed version's largest decline followed 11 points, 16 rebounds and 8 assists. Season production and price moved in opposite directions on 1,365 updates with fixed training versus 1,424 with daily refits. Direction alone cannot establish error. Dollar values use V4 estimates, with no confirmed transactions.

## Reproduction
Run python nil_v59.py PAST STOCK SNAP16 SNAP17 SNAP18 SNAP19 SNAP20 with V5.8 archive inputs, then repeat with --training-end 2025-12-16. Use chronological pre-launch snapshot roots. The moving cutoff is the comparison default. The fixed option is specific to this research window.

15 tests passed via python -m unittest test_nil_v59 test_nil_v58 test_nil_stage test_nil_holdout. Replay tested in stages with cached panels and recomputed fixed forecasts. CLI help checked. No outstanding test failures. No live publisher, persistent storage, independent dollar validation or full-season fixed cutoff test.

**Next step** — Rescore prior and updated player lines under identical team and matchup inputs to isolate the cause of large moves before use in offers.
