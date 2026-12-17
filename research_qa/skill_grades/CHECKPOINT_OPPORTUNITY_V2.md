# Opportunity review · December 17, 2026

Branch `skill-opportunity-v2` from 07e672a. Private replay only. V1 remains the production model. The 20-column candidate explores the effect of adding opportunity information to every grade. The five-column shortlist keeps only improvements in both time windows. Neither is an approved feed.

## What changed

3PT Shooting uses an empirical correction to the existing career and FT posterior. Fit next-season errors on 2024 and 2025 attempts using the log shortfall in career attempts relative to minutes and FGA, with the existing career decay. Ten pseudo-attempts stabilize each ratio. Scale by the existing prior weight, halve the fitted effect and apply effective minutes / (effective minutes + 100). Bound the probability reduction at eight percentage points. Preserve the Synergy correction and grade scale. With no minute history the adjustment is zero.

On 2,032 returning players taking 177,284 threes in 2026, attempt-weighted squared error on player percentages fell 0.43%. Among 192 with 400+ effective prior minutes and under one 3PA/40, observed 29.68%, baseline 31.31%, full adjustment 28.27%, revised 29.93%. Error fell 2.15% in this group. The attenuation was chosen after seeing this year so this is development evidence. Only returners with at least 100 minutes both years and a later attempt can inform accuracy. A player who never shoots has no observed accuracy target.

Other skills use sensitivity tests on the V1 grade scale. These are heuristic adjustments, not 19 newly fitted Bayesian models. Estimate usage against DI average using 150 minutes of typical exposure. Rate skills use makes, attempts, assists or boards per minute or per rebound opportunity. Efficiency skills use attempts, actions or possession load per minute and attenuate as direct trials accumulate. Discount last-season evidence for threat, passing and turnover load. Require 90% matched shot minutes for zone and assisted/unassisted outcomes. Leave absent matchup or play reports alone. Screen and post already have V1 role adjustments. For defensive assignments and lineup data test only shrinkage toward 50. A low matchup count can reflect assignments. No cost, film labels or staff fields enter the calculations.

## Forward component comparisons

Change in Spearman correlation with later outcomes. Positive means better ordering. A uses the earlier research grades through Dec 10–11 and Dec 12 checks from CHECKPOINT_20261214_BAYES_REVIEW.md. B uses the exact Dec 13 feed and games Dec 14–16, with Synergy increments through Dec 15. The historical A baseline predates some production adjustments. Tests measure components including unassisted makes per minute, points per screen or post and on-court turnover rate. None fully identifies player ability. Decision uses the largest action count on refresh as a proxy for the earlier primary family. Incremental reports may include corrections.

|Skill|A n|A change|B n|B change|Shortlist|
|---|---:|---:|---:|---:|---|
|3PT Shooting|1347|+0.00141|1391|+0.00417|Yes|
|3PT Threat|1995|-0.00218|2083|-0.00275|Hold|
|Finishing|1110|-0.00041|1139|-0.00002|Hold|
|Midrange & Touch|1097|-0.00059|1077|-0.00392|Hold|
|Shot Making|1597|-0.00026|1583|-0.00028|Hold|
|Rim Pressure|1813|-0.00137|1791|-0.00092|Hold|
|Shot Creation|1813|+0.00323|1791|+0.00221|Yes|
|Playmaking|1995|-0.00182|2083|-0.00137|Hold|
|Shot Selection|1597|-0.00347|1583|-0.00350|Hold|
|Decision Making|1394|-0.00172|737|-0.00389|Hold|
|Ball Security|1874|-0.00064|1969|-0.00068|Hold|
|Off-Ball Offense|1813|-0.00118|1791|-0.00176|Hold|
|Screening & Rolling|1228|+0.00436|587|+0.00761|Yes|
|Post Scoring|426|+0.00324|195|+0.02414|Yes|
|Perimeter Defense|1688|-0.00038|836|-0.00040|Hold|
|Interior Defense|779|+0.00142|371|-0.00026|Hold|
|Rim Protection|1186|-0.00017|1343|+0.00060|Hold|
|Defensive Disruption|1188|+0.00049|1344|+0.00101|Yes|
|Offensive Rebounding|1122|-0.00235|1244|-0.00219|Hold|
|Defensive Rebounding|1124|+0.00141|1245|-0.00043|Hold|

The intermediate Dec 12 to Dec 13 check also improved shooting (.1135 to .1205, 449 players) and creation (.2629 to .2658, 604 players). The shortlist was chosen on these short comparisons. Small gains may be noise, especially for disruption. There is no independent season confirmation or multiple-testing correction. Sparse assisted/unassisted makes can reflect misses as well as opportunities. Unrecorded contests are not proof of inability. Check team-specific role changes before adoption.

## Coverage and reproduction

Dec 13 V1 replay matched all 111,900 grades at ESPN 4dbe3aa and Synergy 5d7f6e2. Dec 15 ESPN 2a13293 and Synergy 12f3b9a used the published V1 feed with all six shooting-group columns independently reproduced. Both candidates retained all 5,595 players. The full experiment changed 28,359 cells. The shortlist changed 4,361 profiles. Changes of at least five points affected 317 shooting, 43 creation, 412 screening, 158 post and 55 disruption grades. Among 821 players with 1–50 minutes and no prior DI minutes in the available history, shooting moved by at most one point. Among 101 with 200+ minutes and zero attempts the median moved from 26 to 20. All 177 with no minutes or minute history retained their shooting grades.

Use the existing daily calculation job inputs in a private checkout. Run daily_publish.py with OPPORTUNITY_RESEARCH=1 on a local feed copy to return the shortlist and full proposal from run() and print aggregate movement. This mode stops before publication. The hosted job remains pinned to V1. Use opportunity_shoot.cjs with historical stats CSV and roster JSON, then opportunity_test.py. For offline checks run opportunity.py with the original Bayesian scratch folder and replay folder containing refresh/before.json. opportunity_replay.py uses the Dec 13 run in v2run, historical history.csv, currentgrades and later ESPN archive f671586 in v2future. Generate follow.json with opportunity_follow.cjs and later.json with opportunity_events.py on the later archive and lower bound 20261213. Keep generated files private. Tested the individual stages on archived batches. The new combined research job has not run on GitHub.

Next step — freeze the five candidates and test on unseen weeks, stratifying by minutes and role before any feed switch.
