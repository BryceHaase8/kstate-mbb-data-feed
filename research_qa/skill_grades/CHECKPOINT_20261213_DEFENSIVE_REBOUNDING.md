# 20 Defensive Rebounding v0.1
2026-12-13 • research-skill-grades-20261212 • d8e3e22

Development version. All 20 skills now have implementations. Use defensive_rebounding_v01.py load, fit and score with a full snapshot, frozen parameters and explicit date. Staff receive only staff_grades. No production changes.

Use the [Rim Protection archive](CHECKPOINT_20261213_RIM_DEFENSE.md) and [rebound estimator](CHECKPOINT_20261213_OFFENSIVE_REBOUNDING.md) with a separate defensive fit. Reconstruct ten players at each board. Count one chance for each defender on a player-credited rebound, including free-throw rebounds. Exclude dead balls and team boards. Verify on-court defensive totals and reconcile player-game defensive wins to ESPN. From 1,367 verified games exclude 83 identity, 40 shooter, 65 rebounder and nine substitution issues, then nine box mismatches. Retain 1,161 games with 73,697 chances and 51,665 defensive wins. Across 1,159 games common to both replays, all 73,581 events had opposite team outcomes, reversed lineups and identical rebounder IDs.

Fit beta-binomial moments through Nov 20. For box-only games use individual boards and estimate chances from minutes and training pace, bounded below by observed boards. No double counting. Stabilize each player's recovery share toward the DI mean, map through fixed prior quantiles and center the prior at 55. Same scale across roles. As of Dec 11 all 5,587 graded, 4,748 with verified chances, 459 box only and 380 neutral defaults. Range 2–100, median 55. Three at 100, 39 at 90+ below 100 minutes. Correlation with Offensive Rebounding .621 for 1,492 players with 100+ chances on each side.

## Forward checks
Develop team recovery comparisons Nov 21–30. Freeze Nov 30 grades for Dec 1–11 evaluation on 303 games and 19,213 decisions, including 13,561 defensive wins. The individual Brier loss was .120051 vs .120097 for estimated exposure from minutes, .120389 for typical role rates and .122104 for raw share. Game bootstrap difference vs minutes −.000081 to −.000009. Small improvement. Players below 45, 45–64 and 65+ personally recovered 10.16%, 13.30% and 18.17%. High exceeded low within each of five earlier estimated lineup roles. Roles use the most common publisher slot by verified minutes and are heuristic.

Team recoveries were 70.48%, 70.42% and 70.86% in those bands. Player exposures overlap. Comparing lineups with and without a 65+ defender in 241 team-games, harmonic-weighted difference +1.93 percentage points (2,000 game bootstrap range −1.09 to +4.81). Team recovery Brier loss .206370 with the lineup model vs .206371 individual plus context and .206277 team baseline. Keep the grade focused on personal collection. Team impact, box-outs, assignments and contested boards cannot be reliably separated here.

Run OPENBLAS_NUM_THREADS=1 python3 defensive_rebounding_test.py "$ARCHIVE". National replay, exposure and identity checks, cutoff isolation, paired replay, grade-only output and regression checks for grades 17–19 passed. Keep player records and parameters private.

Next task — run the internal Bayesian validation across all 20 grades as specified in SKILL_GRADES.md.
