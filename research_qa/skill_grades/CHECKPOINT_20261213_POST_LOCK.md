# 14 Post Scoring v0.1
2026-12-13 • research-skill-grades-20261212 • 6a7e3fb

Development lock. Grade individual scoring per terminal Synergy Post-Up possession, including foul and turnover outcomes. Use the four shot_context_data pins through Dec 10 and ESPN f83b696 roster. Reported PPP reconciled to points within rounding for all four snapshots. Unique athlete and team matches only. No passing credit, team PPC, proprietary shot models or added counts across reports.

Reuse the [screening estimator](CHECKPOINT_20261213_SCREENING_LOCK.md) with a separate post fit, 15-possession reference and evidence threshold, and Dec 9 anchors. This threshold retains 303 players in the latest regular sample and is a reporting choice, not a reliability guarantee. Shrinkage selected on Dec 7–9 increments in training shards 0–95. Model and players remain private. New dated reports can be scored using frozen parameters.

## National checks
- 15,924 possessions across 2,279 players. Of 5,587 graded, 303 had 15+ (p10/median/p90 40/58/77), 1,976 had 1–14 and 3,308 received neutral 55 with no percentile, including 649 with tracking alone. Overall range 21–96, median 55. Five at 90+, one limited. A make versus miss on the next two-point shot can change the grade by up to eight points.
- Tracking available for 2,263 of 2,279. Depth, entry and double-team counts each reconciled separately to All Posts for every matched player. In the 15+ group, at least half of catches within 12 feet vs fewer gave medians 57/58 (163/140). At least 20% doubled vs less gave 58/57 (97/206). Only three had at least half of entries from dribbles.
- Tested 13 separate residual predictors including shot-type frequency and conversion, foul and turnover rates, depth, double teams and entry. Depth and turnover frequency gave small gains against the adjusted estimate but neither beat the pooled baseline in both checks. Retain as context only.
- Dec 7–10 held shards 96–127, 120 players and 265 incremental possessions. Possession-weighted PPP RMSE raw .832, adjusted .698, pooled .696. Retrospective with overlapping tuning dates. Dec 9–10 held subset only 18 players and 49 possessions. On all 72 returning players with 153 later possessions, raw .805, adjusted .650, pooled .646. Team bootstrap 95% interval for adjusted minus pooled −.015 to +.023 (2,000 draws). Snapshot revisions possible. No established predictive advantage over the pooled mean. Recheck with later games and opponent context in joint validation.
- Pearson correlations among 15+ with comparison exposure from the six-grade replay (303) were .409 Midrange & Touch, .341 Shot Making, .175 Rim Pressure and .163 Finishing. Screening & Rolling .123 among 267 with 30+ screens.
- National replay, training isolation, serialization, missing data, tracking exclusion, sensitivity, screening regression and extractor checks passed. From this directory run node post_test.cjs ../.. ../../../syn and node post_review.cjs ../.. ../../../syn. Overlap replay used cached pinned private inputs. No site or scheduler changes.

Next task — develop 15 Perimeter Defense.
