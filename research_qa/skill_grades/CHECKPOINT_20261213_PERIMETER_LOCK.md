# 15 Perimeter Defense v0.1
2026-12-13 • research-skill-grades-20261212 • 2acf463

Provisional development lock for descriptive containment. Match the ESPN f83b696 roster to five Synergy defensive reports on the shot_context_data pins through Dec 10. Estimate rim attempts plus fouls per drive chance, counting each equally. Infer counts only from consistent rounded frequencies. This outcome is a proxy for conceding an advantage. It misses unrecorded deterrence and can penalize helping. Individual assignments, opponent skill, switches and help cannot be isolated.

Compare each report to the other players on the same team, shrinking the teammate reference toward the national action mean and individual differences toward zero. Use the full roster when scoring. Fit nonnegative ridge on Dec 7 features against subsequent drive outcomes through Dec 9 relative to the earlier teammate reference. Select stabilization using drive error on this development window. Exclude athlete shards 96–127 from fitting. Drives, screens, wing matchups and drive turnover frequency had positive weights. Guard and isolation splits remain descriptive. No addition of overlapping opportunities. Points per chance (PPC) serves only as a comparator. Low assignment counts reduce confidence without an offensive usage deduction.

Recompute training means and anchor the grade on Dec 9 with 20+ drive chances. Center the median at neutral and approximate underlying spread using the inverse square root of drive reliability. This is a provisional scale for a multi-report model. Percentiles rank the continuous containment estimate among those with evidence. No usable signal yields 55 with a null percentile.

## Checks
5,587 graded, median 55, range 21–92. 72,662 drive chances. 1,634 with 20+, 3,095 with 1–19, 215 supporting reports only and 643 neutral. Among 20+ with both matchup reports, guard-heavy median 57 (617) and wing-heavy 55 (974). Correlations with drive count .018 and teammate baseline .053 among 20+. These checks cannot establish independence from scheme.

Chance-weighted RMSE for subsequent rim attempts plus fouls per drive. The prediction combines teammate baseline and individual estimate. Grade uses only the individual estimate. Intervals compare model minus team via 2,000 team bootstrap draws.

| Window | Players | Chances | National | PPC predictor | Team | Team + drive | Model | 95% interval |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Dec 7–10 held, overlapping development dates |224|535|.3455|.3462|.3495|.3502|.3503|−.0033 to .0055|
| Dec 9–10 held |102|167|.4091|.4089|.4057|.4047|.4036|−.0069 to .0024|
| Dec 9–10 all |433|748|.4042|.4042|.4063|.4076|.4059|−.0028 to .0019|

Incremental signal uncertain. Snapshot differences can include corrections. Revisit opponent quality, scheme, film agreement and multiweek stability during joint validation. No release or scheduler changes.

Run node perimeter_test.cjs ../.. ../../../syn and node synergy_extract.cjs --self-test. National replay, fold and cutoff isolation, serialization, malformed rates, direction, teammate exclusion, ties, PPC invariance, fallback and extraction checks passed. Keep fitted coefficients and player outputs private.

Next task — develop 16 Interior Defense.
