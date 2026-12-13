# 07 Shot Creation v0.1
2026-12-13 • research-skill-grades-20261212 • implementation a44dd26. Research only. Run here with pinned repositories.

```sh
node shot_creation_test.cjs ../.. ../../../syn
node shot_creation_v01.cjs ../.. ../../../syn
```

Estimate independent shot workload in the observed role. Use unassisted FGA per 40 as the target. Match by athlete/team and cumulative ESPN minutes through Dec 9 and 10, assuming one-day export lag. Require compatible makes and misses for shot splits. Counts alone cannot prove matching games. Do not infer defender separation or shot viability. Putbacks and transition can inflate this proxy. No conversion, PPP, SSQ or SSM in the score.

Fit on the first snapshot outside athlete shards 96–127. Regress the target on off-dribble attempts, isolation possessions and separate drive, pick and post shot-frequency intensities per 40. Rounded frequency times workload is an approximate predictor only. No pooling. Center available signals, cap at three SD and use minutes-weighted ridge with provisional penalty 10% of training minutes. Missing signals contribute no deviation. Estimate prior minutes from between-player variance net of Poisson noise. With w = minutes/(minutes + prior), blend direct and contextual estimates at w and 1−w, then shrink the result toward the training mean with weight w on the blend. Indirect cases use context alone before shrinkage. This conservative overlap rule needs validation. Reference knots use training players with 100+ minutes. Reuse fit and score separately for refreshes. No scheduler change.

All 5,587 graded. Direct 4,185, indirect 586, population 816. Population fallback 60 reflects the observed training cohort and may overstate low-volume players. Limited flag for indirect, population or under 100 minutes (2,532 total, eight at 90+). Min/p10/p25/p50/p75/p90/max 10/32/46/59/63/77/100. Percentiles separate.

Synthetic and national checks passed including reverse-order scoring after fixing a feature-key test mismatch. The shot manifest validator rejected the game-log format during development. Use log-specific season, shard and field checks. One-day held-out diagnostic on 76 players with compatible increments gave minutes-weighted RMSE 3.824 population, 3.148 stabilized direct, 3.102 combined. 54 unchanged-minute profiles had changed unassisted counts or availability. Feed revisions, selection and sparse timestamps limit interpretation. Film, competition, career priors and comprehensive validation deferred.

Next task — review Shot Creation against contrasting player roles before provisional lock.
