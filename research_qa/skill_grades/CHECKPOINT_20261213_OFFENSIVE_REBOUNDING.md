# 19 Offensive Rebounding v0.1
2026-12-13 • research-skill-grades-20261212 • d683068

Development version. Use offensive_rebounding_v01.py load, fit and score with full snapshots and frozen parameters. Pass only staff_grades to the display. No production or scheduler change.

Use the [Rim Protection archive](CHECKPOINT_20261213_RIM_DEFENSE.md). Count one chance per rebound credited to a player on either team while the player evaluated is on offense. This includes credited free-throw rebounds. Exclude team and dead-ball boards. Verify all ten players, rebounder membership, published on-court splits and player-game offensive totals. From 1,367 verified games exclude 83 identity failures, 40 shooter issues, 65 rebounder issues, nine substitution issues and three box disagreements. Retain 1,167 games with 74,080 decisions including 22,157 offensive wins. For games outside that set, use individual box boards and estimate exposure from minutes times training chances per minute, bounded below by actual wins. Reconcile verified and unmatched boards to all individual game logs without double counting.

Fit beta-binomial moments over verified opportunities through Nov 20. Shrink the individual share of chances won toward the pooled DI rate. Fixed beta distribution quantiles map underlying rates to grades with the population mean at 55. Missing exposure receives 55. Revisit sparse extremes (71 grades of 90+ below 100 minutes) in the historical Bayesian pass. As of Dec 11 all 5,587 graded, 4,767 with verified opportunities, 440 box only and 380 neutral defaults. Range 8–100, median 54.

## Validation
Calibrate team recovery models Nov 21–30 on earlier player estimates. Freeze Nov 30 and evaluate Dec 1–11 on 19,295 decisions across 304 games. Players below 45, 45–64 and 65+ personally won 2.61%, 5.42% and 9.80% of later chances. Their teams recovered 28.36%, 29.19% and 30.75%. These exposures overlap. Within 221 team-games, lineups with a 65+ player recovered 0.67 percentage points more than those without (harmonic weights, 2,000 game bootstrap range −2.22 to +3.44 points).

Team recovery Brier loss .205895 with individual opportunity estimates, identical with the extra player lineup term. Minutes proxy .205983, team baseline .206205. Differences vs minutes uncertain. Keep the individual grade. Transition assignments, positioning, box-outs and contested chances remain unobserved. Synergy offensive rebound play types e006e23 supplied 3,825 matched rows. Use only for context. No credit for shooting the putback. 109 grades of 65+ lacked a matched tag.

Run node offensive_rebounding_context.cjs ../.. "$SYN" into a private JSON file, then OPENBLAS_NUM_THREADS=1 python3 offensive_rebounding_test.py "$ARCHIVE" "$JSON". National replay, cutoff isolation, exposure checks, monotonicity, grade-only output and both prior defensive regressions passed.

Next task — develop 20 Defensive Rebounding.
