# 16 Interior Defense v0.1
2026-12-13 • research-skill-grades-20261212 • 3679750

Provisional development version. Interpret as post containment. Use interior_v01.cjs load, fit and score on the full roster. Same ESPN f83b696 and Synergy pins as [Perimeter Defense](CHECKPOINT_20261213_PERIMETER_V02.md), through assumed Dec 12. No site or scheduler change.

Estimate rim attempts plus fouls per attributed defensive post chance. Reuse the perimeter variance estimator and reference scale, fitting separate Dec 9 models for post defense and big matchups on shards 0–95. Compare with precision-weighted teammates excluding the player. Shrink sparse deviations toward neutral. Display only post containment as the grade. Keep big matchups separate because they include other actions and can overlap. Retain all-outcome PPC, rim PPC on big matchups and ESPN personal fouls per 40 for context. PPC is not rim FG%. Exclude blocks and weak-side rim suppression. Assignment difficulty, help, physical leverage and deterrence remain unresolved.

Fit a separate nonnegative slope from Dec 7 to Dec 10 increments for the containment forecast. Test an expanded ridge forecast including big matchup results, post PPC and all-context foul rate. Forecast calibration does not change grades.

## National checks
5,587 graded, range 35–70, median 55. 22,295 post chances across 4,022 players. 625 with 10+ (p10/median/p90 48/55/61), 3,397 limited, 1,565 neutral 55 with null percentile including 521 with only big-matchup evidence. The 10-chance cutoff is descriptive. Big matchup report separately covers 64,046 chances. Grade correlations .407 with big matchup grades (613 with 10+ each) and .111 with Perimeter Defense (485 with 10+ post and 20+ drive chances, same pinned private replay).

Dec 10 to 12 forward replay, 779 returning defenders, 1,135 new post chances. Chance-weighted RMSE national .41525, teammates .41534, calibrated post .41284. Team bootstrap 95% difference vs teammates −.00508 to +.00010. Expanded .41272 overall but .42332 vs .42011 post alone on 196 held players. Retain simpler version. Selection used these comparisons so independent confirmation remains pending.

Bottom and top fifth by earlier continuous estimate allowed 51.7% (136/263) and 39.3% (86/219) rim attempts plus fouls, respectively. PPC went the other way at 1.034 and 1.096. Do not interpret as proven points prevention. Only 159 repeat players had 10+ earlier chances. Snapshot differences may include revisions.

National replay, isolation by player and cutoff, missing data, serialization, directional tests, perimeter regression and extraction passed. Baseline exclusion checked within 1e-12 for rounding. Run node interior_test.cjs ../.. ../../../syn and node interior_review.cjs ../.. ../../../syn. Append a later full Synergy commit and through date to the latter for a new window. Keep fitted models and player outputs private.

Next task — develop 17 Rim Protection.
