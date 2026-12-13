# 18 Defensive Disruption v0.1
2026-12-13 • research-skill-grades-20261212 • 6f28db1

Development version. Use disruption_v01.py load, fit and score, then staff_grades for the grade-only mapping. Keep player records, parameters and diagnostics private. No scheduled or site changes.

Use the [Rim Protection archive](CHECKPOINT_20261213_RIM_DEFENSE.md). Verify on-court opponent turnover totals in addition to shot and lineup checks. Across 1,231 games the denominator includes 144,083 opponent field goal attempts and 30,680 turnovers including team turnovers. This is turnover share of tracked events, not a possession rate. The play feed does not reliably identify offensive fouls drawn or failed gambles. No individual credit for every team turnover.

Estimate Gamma-Poisson priors for steals and personal fouls per minute from Nov 1–20. Shrink each rate toward its pooled mean by minutes. Fit regularized turnover effects for both five-player units and teams. Calibrate jointly on Nov 21–30 with signs constrained so steals can help and fouls cannot help. Foul term effectively zero. Grade the defensive player contribution only with fixed Nov 30 anchors and neutral 55 for no data. Revisit historical priors under the required final Bayesian review in SKILL_GRADES.md.

Synergy e006e23 marginal turnover tags were extremely sparse. Drives 9/76,955, screens 8/82,272 and isolation 1/25,525. Do not pool or score these fields without verifying semantics.

## Validation
Freeze Nov 30, evaluate Dec 1–11 across 317 games, 44,775 events and 7,827 turnovers. Brier loss .143805 vs team context .143894, steals with context .143819 and adjusted lineups .143862. Game bootstrap differences vs team [−.000145,−.000032] and vs steals [−.000043,+.000017]. No established gain over steals with context.

Below 45 vs 65+ had 1.17 vs 1.92 later steals per 40, 3.22 vs 3.29 fouls per 40, 16.23% vs 19.03% opponent turnover event share. Group exposures overlap. Within 308 team-games comparing lineups with and without a 65+ player, harmonic-weighted difference was only +0.07 percentage points. Team scheme and assignments remain confounding.

All 5,587 graded, including 359 box-only and 377 neutral defaults. Median 54, 12 at 100. Inspect sparse extremes in final validation. Staff output contains only grades. Run OPENBLAS_NUM_THREADS=1 python3 disruption_test.py "$ARCHIVE" and node disruption_synergy.cjs ../.. "$SYN". National replay, cutoff isolation, output contract, Rim Protection regression and Synergy extractor passed.

Next task — develop 19 Offensive Rebounding.
