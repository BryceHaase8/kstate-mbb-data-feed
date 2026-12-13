# 07 Shot Creation v0.2 • provisional development lock
2026-12-13 • research-skill-grades-20261212 • implementation 6bf8bc1. Same dates, folds and grade knots as [v0.1](CHECKPOINT_20261213_CREATION.md). Same [role cohorts](CHECKPOINT_20261213_CREATION_REVIEW.md). No production changes.

Run node shot_creation_v02_test.cjs ../.. ../../../syn and node shot_creation_test.cjs ../.. ../../../syn here. Both passed including national replay, synthetic checks and v0.2 reversed scoring with serialized fit. Keep fitted objects private. Use fit(early) and score(current, model) separately.

- Include compatible Post-Up FGA per 40 in the action regression. If context exceeds observed creation, allow extra support bounded by that gap and the positive post term, scaled by post share and squared reliability. No positional bonus.
- Reduce only the direct rate above both contextual prediction and post shot pace, multiplied by the larger transition or offensive rebound FGA share and squared reliability. Missing splits supply no deduction. No assumption of exact event overlap. These are provisional design choices. Neither efficiency nor passing earns credit.
- Report observed isolation, drive, screen-handler and post routes separately. 3,616 profiles have multiple routes. No additive versatility bonus because actions overlap. Ten additional players gained indirect evidence. All remaining 806 population-only profiles use the reference median 55 instead of 60. Keep limited flags.

5,587 scored, 396 up, 2,587 down, 2,604 unchanged. Seven limited 90+. High post-shot median 62 → 61, four still 90+. Holding the refit fixed and zeroing only the Post-Up term lowered 162 of those 164 and raised none. This diagnostic does not establish a gain over v0.1. Deep-post median 58 unchanged. Isolation 88 → 87, handler 85 unchanged. Transition 90+ count 13 → 10 and rebound 1 → 0. Reused 76-player one-day unassisted volume RMSE 3.102 → 3.090. Independent tests, source timing, film checks, role bias and historical priors remain open for the full 20-grade review.

Next task — develop 08 Playmaking.
