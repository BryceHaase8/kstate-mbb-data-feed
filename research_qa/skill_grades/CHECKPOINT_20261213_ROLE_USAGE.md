# 13–14 Minutes and usage revision v0.2
2026-12-13 • research-skill-grades-20261212 • 4ee6c55

For both grades use role_usage_v02.cjs load, fit and score. The [screening](CHECKPOINT_20261213_SCREENING_LOCK.md) and [post](CHECKPOINT_20261213_POST_LOCK.md) v0.1 models remain the efficiency components. Preserve efficiencyGrade and efficiencyPercentile. The current grade reflects demonstrated use as well as efficiency. Recompute grade percentiles among players with direct evidence or a deduction. Unadjusted population defaults stay unranked.

Match minutes from the pinned ESPN logs to the Synergy cutoff. Freeze action rates per 40 on Dec 9 using covered training players with 100+ minutes. Compare terminal post possessions to the post reference. For screening take the better of relative all-screen frequency and relative specialist frequency (larger of roll or pop counts against the same statistic in training). This protects screeners who rarely finish and avoids summing overlapping reports.

Deduct the rounded product of 20 points, proportional shortfall below the reference, and a minutes weight rising linearly from zero at 100 to one at 300. Floor at zero. No volume bonus. The ramp and cap are provisional design choices. An absent report can indicate low use only with matching player and team coverage in the same snapshot, including another player-specific report. Mark inferred_low explicitly. Missing linkage or conflicting screen evidence leaves the baseline intact. Coverage cannot rule out every reporting gap or scheme effect.

National replay through Dec 10, 5,587 grades per skill. Screening changed 2,036 and Post Scoring 2,129. Among 200+ minutes and at most two recorded actions, grades at least 55 fell from 158 to 25 of 257 for screening and 919 to 34 of 1,155 for posts. Of 62 and 740 missing primary rows in those groups, 37 and 716 respectively qualified for inference.

Dec 9 to 10 descriptive check with positive added minutes, coverage on both dates, 100+ initial minutes and nondecreasing counts. Adjusted vs unchanged players had 0.95 vs 9.44 screens per 40 (165 vs 82 players) and 0.10 vs 2.37 post possessions (173 vs 85). One day supports role persistence only. Review penalty size and role changes during joint validation.

Run node role_usage_test.cjs ../.. ../../../syn. National, serialization, monotonicity, missing-coverage and both prior regression suites passed. No site or scheduler changes.

Next task — develop 15 Perimeter Defense.
