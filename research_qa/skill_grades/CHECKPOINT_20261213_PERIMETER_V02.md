# 15 Perimeter Defense v0.2
2026-12-13 • research-skill-grades-20261212 • 51511d3

Development replacement for [v0.1](CHECKPOINT_20261213_PERIMETER_VALIDATION.md), descriptive only. Use perimeter_v02.cjs load, fit, score with full roster and explicit cutoff. Preserve v0.1 for comparison. No site or scheduler change.

Estimate rim-attempt plus foul rate separately for drives, isolations and screens. Use Dec 9 training shards 0–95. Within each action, compare covariance of distinct chances for one player with that of different teammates to estimate individual and shared variation. Fit a precision-weighted teammate baseline excluding the player, then shrink player deviations accounting for residual and baseline uncertainty. These are approximate variance components. Assignments, correlated events, help and deterrence remain unresolved.

The provisional overall grade represents a balanced drive and isolation task, averaging the two standardized estimates before mapping to normal reference quantiles at project anchors. Equal task importance is a design choice. Missing actions contribute neutral. Report screens separately and retain guard and wing context. No summing marginal exposures or penalizing low usage. Flag a 10-point change when neutralizing either task.

## Reused forward replay
The Dec 13 export e006e23 was still latest. Fit excluded later outcomes but model selection reused this window. Freeze Dec 10, measure increments through assumed Dec 12. Bottom vs top fifth of overall grades among returning players, fractional boundary ties, chance-weighted. Lower is better.

| Action | Chances | v0.1 bottom / top | v0.2 bottom / top |
|---|---:|---:|---:|
| Drives |4,254|49.8% / 49.1%|50.7% / 48.2%|
| Isolation |1,370|34.9% / 35.9%|38.1% / 33.1%|
| Screens |4,631|33.2% / 34.7%|32.4% / 34.3%|

Screen-only quintiles 33.77% / 33.69%. A three-action median trial failed the rank sensitivity check. Removing screens moved regular players 11.07 percentile points on average vs 10.36 previously. Screen outcomes remain visible independently. The revised overall grade cannot establish screen navigation ability.

Drive forecast RMSE .33122 vs v0.1 .33242, revised teammate-only .33133. Team bootstrap 95% difference vs teammate-only −.00069 to +.00051. All three action-specific intervals vs team include zero. Predictive benefit beyond team context remains unproven.

Updated replay 5,587 grades, 32–75, median 55. 1,785 observed, 2,970 limited, 49 isolation only, 783 neutral without direct drive or isolation evidence. Among 1,786 with 20+ drives, 37 sensitive vs 377 previously. Compression and changed omission rules contribute.

Run node perimeter_v02_test.cjs ../.. ../../../syn. Regression, cutoff, fold, teammate exclusion, monotonicity, missing data, national screen removal and extractor checks passed. For independent validation run node perimeter_v02_review.cjs ../.. ../../../syn PIN YYYY-MM-DD with the next distinct full export and its through date. Keep coefficients and player outputs private. Retain independent validation as a release gate.

Next task — develop 16 Interior Defense.
