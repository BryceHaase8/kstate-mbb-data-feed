# 05 Shot Making v0.2 • 2026-12-13
Experimental, research-skill-grades-20261212, implementation 3fd040e, base 2f383c4. Retain [v0.1](CHECKPOINT_20261213_SHOT_MAKING_V01.md) as benchmark. No production approval.

Use 19 Synergy reports with validated makes and attempts only. Stationary, movement, off-dribble, assisted, unassisted, ten offensive play types and four three-point contest distances. Separate twos and threes. No SSQ/SSM, ranks or modeled Synergy points. No inferred joint bins, assumed nesting or mutually exclusive partitions.

Match positive splits to compatible season box makes/misses through the day before each export. Require compatible PBP coverage. For each report and shot value, estimate the within-player FG difference from remaining attempts using mixed peers outside the player's fold, harmonic exposure weighting, ≥30 peers and ≥100 attempts on both sides. Estimate the usual report share given ESPN expected conversion and shot mix via attempt-weighted ridge regression. Target adjustment uses share minus predicted share times peer gap and covered attempts. Average alternatives within family and then families separately by shot value. Bound the resulting expectation, preserve original attempt count, actual points, shrinkage, historical prior and scale. The change is at player level, leaving ESPN-only zone attribution separate.

Assumptions include same-period box alignment, representativeness of graded attempts, conditional coverage of positive splits, ridge penalty and equal weighting. Compatibility does not prove event alignment. Other within-player differences can confound gaps. ESPN mix controls reduce redundancy but cannot identify true joint associations. No context fallback changes without eligible evidence.

## National diagnostic
5,587 grades, 4,617 adjusted (4,408 twos, 3,885 threes), 4,421 multiple families. 1,123 up / 1,518 down / 2,946 unchanged. Mean absolute change 0.728, max 8. Min/p10/p25/p50/p75/p90/max 0/28/39/49/56/72/99. Two 90+ history-only grades unchanged. Profiles used / rounded grades changed when removed, including redistribution of remaining weights: creation 4,406/992, assisted 4,380/1,687, contest 3,320/301, play 4,617/1,576. Effects do not sum.

## Dated checks
ESPN f83b6961d06270bcdd20068c131fa5a612df60ce. Synergy December 8–11 pins in shot_context_data.cjs, latest e4d71d726cb5a88cef166ea96064e8c9bde6547c. Freeze ESPN history through preceding day, omit export day, score following day vs realized ESPN above-expectation field points. Attempt-weighted player RMSE per 100 FGA (lower better):

|Test|Reports|Players|FGA|v0.1|v0.2|
|---|---|---:|---:|---:|---:|
|Dec 9|Contest + play|699|4,336|47.214|47.221|
|Dec 10|Contest + play|269|1,682|47.790|47.793|
|Dec 11|All 19|237|1,532|48.602|48.651|

Full test, adding one family alone: creation 48.646, assisted 48.718, contest 48.600, play 48.603. No observed aggregate gain. One day with all families, shared games, and a target based on ESPN difficulty limit inference. This tests predictive carryover, not the validity of every context adjustment. Do not optimize weights on these dates.

From this folder with both Git histories (sibling synergy-data-feed clone named syn, all four revisions available):

```sh
for f in shot_making_v02_test shot_making_v01_test midrange_v02_test midrange_v01_test rim_v02_test rim_pressure_v01_test finishing_v01_test pbp_extract synergy_extract; do node "$f.cjs" --self-test || exit 1; done
node shot_making_v02.cjs ../.. ../../../syn
```

140 synthetic assertions passed, v0.1 national regression identical. Initial grade units error caught by fallback assertion and a diagnostic helper typo corrected before successful run. Repeated national and full-family diagnostics matched. Aggregate CLI only. No private exports committed.

Next task — validate all four families on additional dated games, prioritizing assisted and movement sensitivity before selecting a research version.
