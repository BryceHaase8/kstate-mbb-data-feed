# 09 Shot Selection v0.2 • provisional development lock
2026-12-13 • research-skill-grades-20261212 • 0002ad2. Same [v0.1 inputs, expectation and grade knots](CHECKPOINT_20261213_SHOT_SELECTION.md) plus dated shot_context_data snapshots. No site or scheduler changes.

Run node --max-old-space-size=4096 shot_selection_v02_test.cjs ../.. ../../../syn and node shot_selection_v02.cjs ../.. ../../../syn. Keep fitted objects and players private. Fit and score separately. National replay, reversed order, final-date outcome perturbation, missing split and neutral checks passed. Also passed Synergy extraction, Shot Making context and v0.1 synthetic checks.

Within workload groups, model early expected shot value relative to peers using assists and offensive rebounds per 40. Exclude held athletes and the target fold, ridge regularize, clip centered rates and stabilize with 100 minutes. Subtract that expected role difference from the selection margin. This is a proxy for opportunity constraints. Reporter positions do not affect grades.

Selection-only extraction recovers blank three-point makes only when total misses or reconciled two-point makes prove zero. Complete candidate partitions rose from 25 to 166. Fit each marginal report separately on Dec 7 coverage with the Shot Making mixed-peer benchmark, excluding held and target folds. Compare actual and expected shares conditional on shot mix, average point adjustments across usable reports, preserve shot counts. No individual contest labels. 3,834 compatible profiles, 1,800 grade changes versus role-only, maximum five. Dec 7 forecasts against realized points per FGA on 706 later shots from 107 held players had RMSE 0.494050 without vs 0.494085 with contest context. Retain as provisional context. No demonstrated predictive gain.

Fit additional shrinkage tapering to zero at 30 attempts on Nov 21 to Dec 7 shot mix. Training selected zero extra. Among 676 sparse held players RMSE 0.09085 versus 0.09290 adding 40 tapered attempts. Keep original stabilization. 5,587 graded, 897 neutral, 1,980 higher and 1,830 lower. Grades ≥90 fell from 348 to 273, including 105 to 82 below 30 attempts. Flag these and rim shares ≥65% separately.

|Overlapping roles with ≥30 attempts|N|Median v0.1 → v0.2|
|---|---:|---:|
|Rim share ≥65%|123|96 → 95|
|High workload, ≥40% threes and ≥10% pull-ups or stepbacks|120|48 → 51|
|Midrange share ≥25%|366|30 → 35|
|Low workload, ≥50% threes and ≥50% compatible spot-up share of box threes|28|41 → 51|

Actual player examples selected at median grade with most attempts. No film, clock or available-alternative verification. Scores measure shot diet. Revisit dependence on role, contest data, and sparse extremes after 20.

Next task — assess support for 10 Decision Making under the research evidence requirements.
