# 15 Perimeter Defense validation
2026-12-13 • research-skill-grades-20261212 • 0e9f45a

**Reopen for research. Descriptive only.** This supersedes the [development lock](CHECKPOINT_20261213_PERIMETER_LOCK.md). Retain v0.1 as a frozen comparator. No evidence yet for using fine grade differences or elite labels in decisions. No production changes.

## Fresh forward check
Fit without the new snapshot. Freeze grades through Dec 10. Use the Dec 13 pregame export e006e239741996346332f9e7346333bb2e419d51 (assumed through Dec 12) only for subsequent outcomes and a separate updated replay. Keep the same roster. Snapshot changes can include corrections. Drive target is rim attempt plus foul frequency, lower is better. Require a valid earlier count and positive incremental chances.

1,688 players from 222 teams, 4,254 later drives. Chance-weighted RMSE national .33208, teammate baseline .33172, teammate plus drive only .33189, full .33242. Full minus teammate 95% team bootstrap interval −.00074 to +.00215. Held athlete subset (418, 1,048 chances) full .34238 vs teammate .34345, interval −.00415 to +.00188. At 20+ earlier drives (827, 2,449 chances) full .31367 vs teammate .31305. Removing screen contribution gave .33173 overall. No demonstrated incremental advantage.

| Frozen grade | Players | Later drives | Predicted | Observed | Points per chance |
|---|---:|---:|---:|---:|---:|
| Below 45 |216|597|51.8%|49.4%|1.082|
| 45–64 |1145|2722|48.6%|50.3%|1.018|
| 65+ |327|935|44.4%|49.2%|1.046|

High minus low observed −0.22 percentage points, 95% interval −5.68 to +5.38 (3,000 team resamples). Within 131 teams represented in both bands, +0.80 points weighted by harmonic exposure. Opponent quality, assignment and help remain uncontrolled. Later chances need not be independent.

Exploratory high minus low for the same endpoint on separate reports, in percentage points. Screens +1.26, isolation −1.66, guards −2.45, wings +5.11. Wing result runs opposite the intended direction (nominal interval +0.18 to +10.18). Multiple comparisons and overlapping reports warrant replication. Do not pool counts.

## Stability and use
Updated replay grades all 5,587. 1,786 with 20+ drives, 2,969 limited, 211 support only, 621 neutral. Among the 1,688 repeat players the median absolute shift was 2 and 22 moved 10+. Cumulative snapshots share earlier games. Stability here does not establish prediction.

Use perimeter_diagnostics.cjs diagnostics with the complete roster, frozen model and explicit date. It returns descriptive_only, omitted-component scores on the same scale and flags absolute changes of 10+ (review heuristic). Among 1,786 with 20+ updated drives, 377 triggered at least one flag and 208 triggered the screen flag. Among the 133 graded 75+ in that group, 117 and 67 respectively. Sensitivity partly reflects distance from neutral. Omission is not a replacement model or confidence interval.

Run node perimeter_validation.cjs ../.. ../../../syn for aggregates and node perimeter_validation_test.cjs ../.. ../../../syn for checks. Original tests, frozen cutoff, roster, team contrasts, sensitivity and extractor tests passed. No film or matchup-level verification. Keep player data and model private.

Next task — compare separate drive containment and screen defense estimates against v0.1 on a new independent window.
