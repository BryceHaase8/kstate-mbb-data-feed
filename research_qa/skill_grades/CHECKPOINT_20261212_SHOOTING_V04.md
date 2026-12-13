# Shooting/Threat v0.4 — within-player marginal difficulty (2026-12-12)
Branch: research-skill-grades-20261212. Implementation: 2df47e2ab87922f98384fa1b4c1e50dea0668348. Entry point: shooting_grades_v04.cjs. v0.2 comparator and v0.3 retained; experimental only.
- For each compatible marginal report, estimate the peer context-minus-complement conversion gap from mixed player/team profiles, weighted by a*b/(a+b), with a=context attempts and b=remaining ESPN attempts. Reference mix is the attempt-weighted context share of those same peers. Remove all records for the target athlete; require >=100 peer attempts on each side and >=2 mixed peer records. Adjustment to makes = (current ESPN attempts * peer reference share - observed context attempts) * peer within-player gap. This controls player-level conversion differences, not every confounder. Missing reports are unknown; no zeros imputed. Full-context targets use mixed-peer estimates. Equal average of available marginal alternatives avoids weighting exposure twice; complete-partition method and equal-family/PBP ensemble unchanged. Original posterior, gates, anchors and fallback preserved. No fitted private rates or raw data stored.
- National run in JS isolate using identical pinned inputs for v0.2/v0.3/v0.4: ESPN f83b6961d06270bcdd20068c131fa5a612df60ce and Synergy e4d71d726cb5a88cef166ea96064e8c9bde6547c. 25,553 ESPN source rows, 26,829 retained extracted Synergy rows (prior 31,182 referred to report rows, not necessarily retained), 5,587 profiles. PBP intentionally excluded from all three for comparable Synergy-only diagnostic. 3,499 adjusted, 3,494 creation/3,444 contest; 2,994 of 3,406 Shooting and 3,158 of 4,173 Threat graded profiles adjusted. No coverage change.
- v0.3 reproduced: 0 up/1,445 down Shooting; 0 up/220 down Threat. v0.4: 189 up/322 down Shooting, mean absolute grade change .151, max 2; 24 up/41 down Threat, mean absolute .016, max 1. Median grades unchanged from v0.2 (55/56), grade-100 counts 10/17 unchanged. Raw ensemble correction: 1,148 positive, 2,351 negative, mean -.0183 makes; no forced centering or symmetry. Directional diagnostic now passes; predictive benefit NOT established.
- Report semantics audit: 4,322 current 3PA profiles. Positive compatible report coverage Stationary 3,066; Movement 2,839; Dribble 1,674; 0+ 1,977; 4+ 2,525; 6+ 2,809; 10+ 1,754. Mixed peer counts 2,980/2,804/1,665/1,968/2,503/2,778/1,741 respectively. Creation 119 disjoint arithmetic candidates; contest 24 disjoint candidates, no nested candidates. Adjacent positive compatible contest pairs violate nesting (makes or misses increase in higher threshold) for 1,314/1,629 (0→4), 1,440/2,131 (4→6), 227/1,480 (6→10). Reject universal cumulative-threshold interpretation; arithmetic alone does NOT prove exclusive bins or event alignment. Treat reports as separate marginal contexts pending definitions. Missing or incompatible evidence never assumed zero.
- Tests: v0.2 9, v0.3 18, v0.4 22 synthetic assertions passed; same-input national runs completed, all unchanged fallbacks exact and grades bounded. New tests include reference mix zero, harder/easier signed directions, overlapping alternatives, athlete exclusion, full-context target and selection-confounding fixture. Full local Node CLI/integrated national PBP not run. All methods provisional, no independently validated historical Synergy context benefit, no independent Threat versatility coefficient. No production approval.
- Next single milestone: execute v0.4 with the existing full national shot PBP shards alongside seven Synergy reports, compare v0.2 and v0.4 using the same pinned inputs, verify ensemble/fallback and compact signed results. Historical context holdout and report semantic confirmation remain release gates; Finishing queued after shooting review. No main, staff data, workflow or Netlify changes.

## Integrated national validation • 2026-12-13
Branch research-skill-grades-20261212, base e09790add18f25538d1f51bc82bf934e2310047c, QA implementation 9ba1682b5b6433586364cbed85ab10eb436db44b. Unchanged models. From repository root with both Git histories containing the above pinned commits (ESPN also supplies PBP), Node 24.22.3:

```sh
d=research_qa/skill_grades
for f in shooting_grades_v02 shooting_grades_v03 shooting_grades_v04 national_run; do node "$d/$f.cjs" --self-test || exit 1; done
node "$d/integrated_shooting_qa.cjs" . ../syn
```

../syn is the local synergy-data-feed clone. Synthetic assertions passed 9/18/22/12. Aggregate repeat matched byte for byte. No-PBP signed counts exactly reproduced above. 25,553 ESPN rows, 26,829 extracted rows across seven reports, 128/128 shot shards, 4,746 PBP rows, 5,587 profiles. Of 4,322 with 3PA, 1,626 matched makes and attempts, 2,491 possible subsets, 3 conflicts and 202 unavailable. Only matches contributed location (8,283 corner, 16,920 above break, 3,321 deep attempts). Count equality cannot verify identical events. Check subset selection before relaxing this gate.

Synergy applied to 3,499 (2,994 Shooting and 3,158 Threat graded), creation 3,494 (3,375 marginal), contest 3,444 all marginal. Both sources 1,185, neither 1,647. In 443 overlapping profiles location opposed Synergy. Independent family runs reconstructed the equal-family mean within 1e-10. Never stack attempts. Among Synergy users raw ensemble corrections 1,141 positive and 2,358 negative, mean −0.01544 makes, seven clipped at feasible boundaries. Directional imbalance remains. Missing-family fallback, grade bounds, profile alignment, unchanged eligibility, historical scale mapping and ability × rate checks passed.

Both versions share these summaries (n / min / p10 / p25 / median / p75 / p90 / max / 100s). Shooting 3406 / 15 / 28 / 41 / 55 / 68 / 83 / 100 / 10. Threat 4173 / 0 / 26 / 41 / 56 / 71 / 86 / 100 / 17. Reference sample sizes 3,264 and 3,867 (2025 season). Scale consistency only, predictive calibration untested.

|Paired change, same scale|Shooting up/down|Threat up/down|
|---|---:|---:|
|Integrated v0.4 vs v0.2 with location|184/294|26/34|
|Integrated vs Synergy without location|37/30|6/3|
|Integrated vs ESPN alone|187/312|25/39|
|Location alone vs ESPN|83/101|12/18|
|Creation alone vs ESPN|198/330|26/40|
|Contest alone vs ESPN|212/341|24/40|

Integrated vs v0.2 mean signed / mean absolute / max absolute grade changes −0.03259 / 0.14063 / 2 and −0.00192 / 0.01438 / 1. Source effects depend on averaging and rounding, so do not sum them. ESPN supplies history, FT, volume and current evidence throughout. No independent source accuracy claim. Threat remains a production proxy. Test versatility only if it adds future information beyond ability and rate. No release until report definitions and time-forward context validation are established.

**Next task** — Review integrated shooting results and decide whether to proceed with a historical context holdout. Finishing paused.
