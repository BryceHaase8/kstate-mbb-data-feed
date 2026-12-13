# Midrange & Touch v0.2 • 2026-12-13
Research version frozen for comparison, no production approval. research-skill-grades-20261212, implementation 1891280, base 4524174. [v0.1 and definitions](CHECKPOINT_20261213_MIDRANGE_V01.md). ESPN f83b6961d06270bcdd20068c131fa5a612df60ce and Synergy e4d71d726cb5a88cef166ea96064e8c9bde6547c. No new verified shot shards at f369b055c35ff8490a3cebe540d4d8a09e90409f.

## Model
Keep the FT-informed v0.1 forecasts for short paint and longer twos with partial evidence sharing. Test a stabilized prior-season DI three-point deviation relative to training peers, attenuated as direct evidence accumulates. Test zone-centered distance and ESPN text cells (pull-up, floating, other). Unknown labels have no adjustment. Fit the added terms on Nov 13–21 targets using evidence through Nov 12. Historical accuracy selected, context adjustment rejected. Full-snapshot Synergy floater PPC stays descriptive. No backdating. Common zone mix, reference athletes (805 with ≥10 early attempts) and score knots as before with updated forecast values.

## Testing
From this folder with pinned Git data and sibling Synergy clone syn:

```sh
for f in midrange_v02_test midrange_v01_test rim_v02_test rim_pressure_v01_test finishing_v01_test pbp_extract synergy_extract; do node "$f.cjs" --self-test || exit 1; done
node midrange_v02.cjs ../.. ../../../syn
```

89 assertions passed. Repeated scoring matched. v0.1 aggregates reproduced exactly. Removing later records left the fit unchanged. Keep fit(trainingPeople) private and pass the same artifact to score(updatedPeople,fitted) on future refreshes. CLI for pinned research only.

Three held-out athlete groups (ID modulo 128 shards 0–31, 32–63, 64–95). Refit on the other two groups, forecast post-Nov 21 shots from earlier evidence. 2,683 players, 20,051 shots. Shot Brier zone-only .239800, v0.1 .239721, v0.2 .239675, full context .239689. Approximate player-clustered 95% difference vs v0.1 [−.000157,+.000065], ignoring dependence from shared training and games. Exploratory subgroup with no early attempts (317 players, 908 shots) .232292 → .231688. Original reused holdout (930 players, 6,753 shots) .238575 → .238603. No conclusive overall accuracy gain.

Early grade bands 0–39 / 40–59 / 60–79 / 80–100 had later FG% 39.4 / 39.8 / 41.1 / 41.6 in expanded test vs 38.6 / 40.1 / 36.9 / 45.5 in original holdout. Treat small differences cautiously. No fresh time window yet. Require independent future calibration before release.

All 5,587 graded. 4,228 direct, 808 indirect, 551 population only. 3,730 up, 1,419 down, 438 unchanged vs v0.1 including recalibration. Min/p10/p25/p50/p75/p90/max 18/30/40/52/59/73/100. 170 at 90+, three with only indirect evidence. Keep evidence labels visible and avoid counting shared FT and 3PT evidence again in composites.

Next task — 05 Shot Making after user review.
