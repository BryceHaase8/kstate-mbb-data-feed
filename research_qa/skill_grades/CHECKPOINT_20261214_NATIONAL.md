# National basketball review
2026-12-14 • research-skill-grades-20261212 • 5710d62

[Distributions, cohort medians, overlap and underlying comparisons](NATIONAL_REVIEW_20261214.md)

Keep the research grades. Hold public deployment. No production or staff output changes.

## Basketball findings
- All 5,587 roster keys matched. All 111,740 grades are integers in range. At 150+ minutes there were 2,498 players including 106 Big 12, 307 listed freshmen and 1,014 with positive 2026 minutes for another DI team. All 14 K-State players included for roster review, eight in the established comparison.
- The 1,000 top and bottom slots included 710 distinct players. All 20 top groups beat their lower group on the pooled component among measured players. Inputs overlap the grades. This checks direction and is not a predictive or film test. Fourteen of the bottom 25 shooters had no current three-point attempts. Historical estimates and opportunity volume need separate interpretation.
- The largest absolute correlation of 190 pairs was .660 between Shot Making and Midrange & Touch. No clear duplicates. The near-zero relationships for Shot Creation with Shot Making and Interior Defense with Rim Protection merit basketball review because restricted ranges and noisy measurements can also weaken correlations.
- Among established players, median Shot Making was 60 in the five power conferences and 38 in the three selected smaller conferences. Observed three-point percentages were 35.5% and 31.6%. This does not isolate schedule or player mix. Do not impose a conference adjustment from this comparison. Conference labels use prior-season team membership. 41 class records were unavailable or unmatched.
- Among players under 60 minutes, 285 grades reached 90. All 34 such grades at zero minutes had earlier playing history. Of 126 high Threat grades, 120 had a prior three-point attempt. No automatic cap recommended.
- Under 60 minutes, 36 high offensive rebounders had median 7.5 verified chances plus possible box fallback, four entirely box-based. For 21 high defensive rebounders the corresponding numbers were 11 and two. Among Nov 30 high grades under 60 minutes with later chances, 18/23 offensive and 12/16 defensive stayed high through Dec 12. None fell 15 points. Later individual recovery rates were 44/303 and 44/186 versus 742/5814 and 1087/4925 for high grades at 60+ minutes. Small selected groups. Continue monitoring.
- National maxima of 78 for Screening & Rolling, 75 for Perimeter Defense and 67 for Interior Defense are a material interpretation issue on a common scale. Preserve the current shrinkage during review. Avoid mechanically stretching rankings to 100. Validate whether conservative estimates and role deductions explain the gaps before release.

## Reproduction
Use the private [Bayesian review](CHECKPOINT_20261214_BAYES_REVIEW.md) inputs. From f83b696 export data/roster_2027_class_evidence.json as class.json and public/research_team_context.json as team.json in D. Run from this folder.

```
python national_review.py "$D" "$OLD" "$NEW"
OPENBLAS_NUM_THREADS=1 python review_rebounds.py "$NEW"
```

Both scripts passed. Only national.md may be copied into the public research branch. Keep wildcats.csv, conference.csv, extremes.csv and audit.csv private. Audit gaps compare grade and contemporaneous component ranks above the positive median exposure threshold, including ties. They identify review cases, not verified errors. The source snapshots are unchanged from the previous review. No new independent shot or Synergy data, end-to-end refresh, staging or website tests.

Next task — audit common-scale calibration for Screening & Rolling, Perimeter Defense and Interior Defense by exposure before deciding whether to alter anchors.
