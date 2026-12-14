# Scale and Bayesian review
2026-12-14 • research-skill-grades-20261212 • 3721751

Use the moderate scale candidate in the next private comparison. Keep the current forecast models, all usage deductions and the original scorers as benchmarks. No website or scheduled changes. No new independent window. ESPN f58924d and Synergy e006e23 remain the latest pins checked.

## Why the range is narrow
Screen efficiency is mapped against estimated underlying variation before shrinkage. Defense estimates individual variation separately from shared team variation. Perimeter averages two standardized tasks, leaving a missing task at the prior. Posterior estimates generally vary less than underlying skill. Changing forecast shrinkage to widen the display would also change predictions.

In scale_review.cjs use fitCandidate(skill, input) with screen, perimeter or interior, freeze the resulting private model, then scoreCandidate(input, fit, date). Inputs use role_usage_v02, perimeter_v02 or interior_v01 respectively. Output is key and integer grade. Use matched full snapshots. Keep the Dec 9 reference fixed. Among development players with 30 screens, 20 drives or 10 posts minimum, measure root mean square standardized distance from neutral. Full expansion divides by this distance. Moderate expansion divides by its square root. This is an exploratory compromise. Screening uses the original PPC knots and applies usage deductions after mapping. Neutral remains 55 before deductions. No dynamic percentile reranking.

|Dec 10 grade|Original|Moderate|Full|Moderate 90+|Full 90+ below threshold / total|
|---|---|---|---|---|---|
|Screening & Rolling|33–78|16–96|0–100|7|1 / 75|
|Perimeter Defense|33–75|14–92|0–100|2|27 / 134|
|Interior Defense|35–67|14–82|0–98|0|27 / 54|

None of the moderate 90+ grades fell below the exposure thresholds. Across Dec 9–10 players with more primary chances, 1, 0 and 0 moved at least 15 points versus 3, 18 and 8 with full expansion. Among initially sparse players, mean absolute moderate movement was 1.81 on screens (Dec 9–10), 2.58 on perimeter and 3.11 on interior (Dec 10–12). Dec 12 defensive maxima were 91 and 88. No Dec 12 screening grade replay because matched usage inputs were unavailable.

## Bayesian check
Dec 10 predictions against valid Synergy increments through Dec 12 for held athlete shards 96–127. Lower loss is better. Screen loss is opportunity-weighted squared error on later player PPC. Defense uses event Brier loss on rim attempts plus fouls. The last column shows later rates by moderate grade below 45, 45–64 and 65+. Drive and isolation samples can overlap.

|Measure|Players / chances|Raw|Current|Half prior|Double prior|Later rates|
|---|---|---|---|---|---|---|
|Screen|301 / 1284|.359753|.309362|.308247|.310090|.885 / .894 / 1.047|
|Drive|418 / 1048|.264821|.251497|.251127|.251811|.608 / .514 / .395|
|Isolation|229 / 353|.258000|.224615|.223860|.225163|.422 / .363 / .239|
|Post|196 / 293|.313073|.245878|.247654|.248401|.792 / .436 / .424|

Alternatives multiply prior-to-data odds in the native posterior. Post compares these against the incumbent separately fitted forecast slope. In 2,000 paired team resamples, all four raw-minus-current 95% ranges were positive. All eight alternative-minus-current ranges included zero. Conditional on fitted models, ignoring opponent dependence and multiple comparisons. Only 24 low-band and 33 high-band post chances. Ordered bands are descriptive. A monotone mapping alone does not improve the underlying forecast.

## Reproduction
Run node scale_review.cjs REPO SYN D with D holding private inputs.json from the [Bayesian review](CHECKPOINT_20261214_BAYES_REVIEW.md). Fresh and cached aggregate outputs agreed. All 5,587 keys per scale matched the original grades before transformation. Serialization, held-reference isolation, range, neutral and grade-only checks passed. role_usage_test.cjs, perimeter_v02_test.cjs and interior_test.cjs passed with REPO SYN. The original 20-measure bayes_review.py results reproduced exactly. No fresh independent Shot Selection or post sample. No end-to-end scheduler test.

Next task — dry-run the daily refresh with frozen candidates and benchmarks, including delayed Synergy, roster matching and repeat-run checks before website staging.
