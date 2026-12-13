# 12 Off-Ball Offense v0.2
2026-12-13 • research-skill-grades-20261212 • cc0db2c

Locked for development pending validation across all 20. No site or scheduled job changes. Use the [original pins and method](CHECKPOINT_20261213_OFF_BALL.md) through Dec 10 with these revisions.

Estimate assisted field goals received per 40. Each assisted two or three counts once so the target rewards getting available and converting without automatically giving perimeter makes 50% more credit. Synergy retains actual PPP and opportunity rates. Cuts, off-screen and spot-ups received positive weights. Handoffs had zero incremental weight. A zero-weight report alone cannot activate the context estimate. Movement and stationary reports remain descriptive. Unrewarded cuts, spacing and decoy runs are invisible here. Some spot-ups involve drives.

## National review
All 5,587 graded. Both sources 4,749, assists only 346, Synergy only 86, neutral 55 with no percentile 406. Median 54, 206 at 90+ including 22 limited. Limited includes under 100 minutes or under 75% matched minutes.

Overlapping upper quartiles by opportunities per 40 within each role, excluding limited players and requiring 10 role opportunities. Lower median used throughout.

| Role | Players | v0.1 | v0.2 |
|---|---:|---:|---:|
| Cut |192|64|75|
| Off screen |88|85|77|
| Handoff |81|67|64|
| Spot up |546|71|66|
| Movement |594|76|78|

Among players meeting the minutes and coverage rules with at least ten reported shots in each category, movement-leading players had median 63 (1,435), stationary-leading 54 (226), ties 51 (51). Roles and volume differ. Adding movement as a predictor increased error from 2.362 to 2.367. No separate movement bonus.

Pearson grade correlations excluding limited players and requiring positive comparison exposure changed from .294 to .173 for 3PT Shooting and .508 to .301 for Threat (2,509 each), and .271 to .409 for Finishing (2,707). Revisit interior overlap during validation.

Dec 11 exploratory check on 74 held players, same split as v0.1. Convert estimates between units using training assisted points per assisted make through Dec 9. Minutes-weighted RMSE per 40 improved from 2.388 to 2.362 for baskets and worsened from 5.789 to 5.795 for points. Prefer the basket target for role balance. Reusing this small sample for selection precludes an independent validation claim.

## Reproduction
Run node off_ball_lock_test.cjs ../.. ../../../syn and node off_ball_v02.cjs ../.. ../../../syn --overlap from this folder with private inputs. Keep fitted models and player rows private. National replay, training isolation, point-value invariance, serialization, fallback, v0.1 regression and both extraction suites passed.

Next task — develop 13 Screening & Rolling.
