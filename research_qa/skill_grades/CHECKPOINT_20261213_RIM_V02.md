# 03 Finishing and 06 Rim Pressure • research lock v0.2
2026-12-13 • research-skill-grades-20261212 • implementation 1de158f • base ed9a728. [v0.1 comparison, pins and coverage](CHECKPOINT_20261213_RIM_REVIEW.md). No production approval. All 5,587 DI profiles receive both grades. No changes to v0.1 calculations.

Run here with ESPN repository at ../.. and Synergy at ../../../syn, including pinned ESPN event blobs. CLI aggregate only. Use run(root,syn).players privately. Do not publish fitted scales, coefficients, individual results or source reports.

```sh
for f in rim_v02_test rim_pressure_v01_test finishing_v01_test pbp_extract synergy_extract; do node "$f.cjs" --self-test || exit 1; done
node rim_v02.cjs ../.. ../../../syn
```

53 assertions passed. National run verifies previous grades, athlete/team keys, early count reconciliation, reference sizes and bounded scores. Same ESPN f83b6961d06270bcdd20068c131fa5a612df60ce and Synergy e4d71d726cb5a88cef166ea96064e8c9bde6547c. No new shots at f369b055c35ff8490a3cebe540d4d8a09e90409f.

## Evidence and interpretation
Finishing predicts conversion in the player's observed role. Link verified rim shots to raw ESPN event types by game, athlete, team, outcome, coordinates and assist ID. Require equal multiplicity and an unambiguous type. 6,623 dunks, 44,925 layups, 5,038 tips, 2,679 jump shots, 580 unresolved and one generic shot. All count once for conversion. Generic and unknown types contribute no dunk mix signal. Logistic model learns historical 2PT deviation, stabilized current conversion and centered dunk share. Compare with reference mix holding conversion fixed (1,288 higher and 2,867 lower). Dunk access can reflect teammates and size. This is not a difficulty-neutral measure of touch.

Pressure forecasts attempts per 40 with a log-transformed stabilized rate and an exposure-weighted indicator of zero attempts, prior 2PA and FTA volume and matched FTA. Same game reconciliation as v0.1. Keep drive volume and rim/foul frequencies separate from cut and roll activity. No early dated Synergy data to support weighting these overlapping full-snapshot reports. No direct contested-shot or self-creation inference.

## Paired results
Fit early predictors through Nov 12 against Nov 13–21 outcomes on shards 0–95 (72–95 internal smoothing selection). Early training cohorts supply prior centers. Evaluate Nov 21 forecasts on later shots from shards 96–127. Reused partial-season diagnostic, not independent confirmation. Approximate paired 95% intervals assume independent athletes conditional on fit.

- Finishing Brier 0.230598 → 0.229994 (929 players, 7,173 attempts), difference interval [−0.001383,+0.000174]. Without mix 0.230604. No early attempts (77) bias +5.05 → +4.54 pp, Brier slightly worse 0.243931 → 0.244057.
- Pressure minutes-weighted MAE 1.431 → 1.405 per 40 (1,182 players, 81,119 minutes), mean deviance 1.815 → 1.749, difference interval [−0.101,−0.031]. Early minutes with zero attempts (154) bias +0.745 → +0.422, MAE 1.847 → 1.763, still above raw zero 1.669.

Re-estimate v0.1 knots on the same training players (952 Finishing, 2,197 Pressure). Old-scale 90+ counts 236/226 become 182/213. Percentiles separate. Min/p10/p25/p50/p75/p90/max 16/33/46/56/59/73/100 and 7/30/43/56/65/78/100. Finishing 3,524 up, 1,829 down, mean absolute 6.85. Pressure 3,226 up, 1,431 down, mean absolute 1.93. Flag <10 rim attempts and <50 matched minutes (7 and 12 high grades respectively). Zero 90+ Finishing without rim attempts, one 90+ Pressure without minutes. Always display evidence labels. Recheck on fresh games and freeze private anchors before release.

Next task — 04 Midrange & Touch after user review.
