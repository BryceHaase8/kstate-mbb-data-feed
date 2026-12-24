# Skill Grades — methodology and implementation status
[Current Impact RC2 live numeric feed](research_qa/skill_grades/IMPACT_DAILY.md) • Dec 24, impact-v4-audit. [Website handoff](research_qa/skill_grades/IMPACT_SITE_PROMPT.md). Site integration pending.
[Stock Watch V6.0 release candidate](research_qa/skill_grades/NIL_V60.md) • Dec 20 offline staging. V5.5 and [frozen validation](research_qa/skill_grades/NIL_HOLDOUT.md) unchanged.
[Archetype V4.2 website handoff](research_qa/skill_grades/PROFILE_V4.md) on archetypes-v4. PR 40 tested, awaiting approval for publication.
[Possession Battle V1](research_qa/skill_grades/POSSESSION_V1.md) on battle-grades-pilot. One featured individual grade, two team metrics. Live via PR 39, skill-grades-feed/possession.json. Website pending.
[Battle pilot](research_qa/skill_grades/BATTLES_V01.md) on battle-grades-pilot. Five opportunity adjustments live via PR 38. Battle scores research only.
[Opportunity review](research_qa/skill_grades/CHECKPOINT_OPPORTUNITY_V2.md) on skill-opportunity-v2. Historical V2 replay, superseded by PR 38.
Updated 2026-12-14. [Full-roster Shooting and Threat v0.5](research_qa/skill_grades/CHECKPOINT_20261213_SHOOTING_V05.md) supersedes earlier eligibility gates. Both grades cover all DI players with separate evidence flags. Research only.
[Connected grade feed and V8 patch](research_qa/skill_grades/CHECKPOINT_20261214_CONNECTED.md). Public numeric delivery approved. Supersedes the private fixture handoff for website access.
[Two-way archetype pilot](research_qa/skill_grades/CHECKPOINT_20261214_ROLES_V03.md) adds defensive matchup roles to v0.2 offense. [Website IDs and labels](research_qa/skill_grades/ROLE_WEBSITE.md).
[Archetype research pilot](research_qa/skill_grades/CHECKPOINT_20261214_ARCHETYPES.md) separates usage and assignments from grades. No grading changes.
[Website staging handoff and refresh replay](research_qa/skill_grades/CHECKPOINT_20261214_REFRESH.md). Freeze the three moderate scales for private staging. No live deployment or scheduled job.
## Required final validation after grade 20
[First national comparison](research_qa/skill_grades/CHECKPOINT_20261214_BAYES_REVIEW.md) completed 2026-12-14. Keep the current grades pending multi-window validation.
[Further validation](research_qa/skill_grades/CHECKPOINT_20261214_WINDOWS.md) retains current grades and isolates two component candidates.
[National basketball review](research_qa/skill_grades/CHECKPOINT_20261214_NATIONAL.md) covers all 20 grades and flags three compressed scales.
[Scale and Bayesian review](research_qa/skill_grades/CHECKPOINT_20261214_SCALE.md) retains forecast models and adds three moderate display candidates.

Review all 20 skills and their components with hierarchical empirical Bayes models. Learn priors and stabilization rates from historical data available before each cutoff. Compare with current versions on later games, including transfers, newcomers, low minutes, sparse opportunities and high minutes with little usage. Distinguish missing coverage from observed low usage. Preserve a common DI scale and a grade for every player. Check calibration, stability and daily refresh behavior before release.

Use uncertainty internally to determine how strongly evidence updates each grade. Staff see a single grade per skill. Do not display confidence labels, intervals, badges, indicators or confidence tooltips. This supersedes earlier display suggestions. Keep diagnostic fields private and verify the staff output contract in final validation.

## 20 Defensive Rebounding v0.1
[Development checkpoint](research_qa/skill_grades/CHECKPOINT_20261213_DEFENSIVE_REBOUNDING.md). Stabilized defensive board share. Team recovery and role comparisons remain internal.
## 19 Offensive Rebounding v0.1
[Development checkpoint](research_qa/skill_grades/CHECKPOINT_20261213_OFFENSIVE_REBOUNDING.md). Bayesian individual share of offensive rebound opportunities, with box fallback.
## 18 Defensive Disruption v0.1
[Development checkpoint](research_qa/skill_grades/CHECKPOINT_20261213_DISRUPTION.md). Stabilized steals and lineup turnover effects. Separate grade-only output.
## 17 Rim Protection v0.1
[Development checkpoint](research_qa/skill_grades/CHECKPOINT_20261213_RIM_DEFENSE.md). Verified ten-player lineup estimates and stabilized blocks. Review limited high grades.
## 16 Interior Defense v0.1
[Development checkpoint](research_qa/skill_grades/CHECKPOINT_20261213_INTERIOR.md). Post containment estimate. Big matchup context separate. Points prevention unproven.
## 15 Perimeter Defense v0.2
[Revised descriptive grade](research_qa/skill_grades/CHECKPOINT_20261213_PERIMETER_V02.md). Drive and isolation containment with separate screen report. Independent validation pending.
## 13 Screening & Rolling and 14 Post Scoring v0.2
[Minutes and usage revision](research_qa/skill_grades/CHECKPOINT_20261213_ROLE_USAGE.md). Use role_usage_v02.cjs for both grades. Retain v0.1 efficiency separately.
## 12 Off-Ball Offense v0.2
[Development lock](research_qa/skill_grades/CHECKPOINT_20261213_OFF_BALL_LOCK.md). Assisted baskets per 40 with Synergy context. Recheck Finishing overlap during validation.
## 11 Ball Security v0.2
[Development lock](research_qa/skill_grades/CHECKPOINT_20261213_BALL_SECURITY_LOCK.md). Retain workload-adjusted grades with evidence and sensitivity flags.
## 10 Decision Making v0.3
[Automated development lock](research_qa/skill_grades/CHECKPOINT_20261213_DECISION_LOCK.md) supersedes the earlier staff review gate. Measures observed shot and pass destinations. Staff film review optional. Retain evidence flags.
## 09 Shot Selection v0.2
[Provisional development lock](research_qa/skill_grades/CHECKPOINT_20261213_SHOT_SELECTION_LOCK.md) supersedes v0.1. Role and Synergy contest context, with sparse and rim-dependence flags.
## 09 Shot Selection v0.1
[First research model](research_qa/skill_grades/CHECKPOINT_20261213_SHOT_SELECTION.md) compares expected shot value with workload peers and earlier player ability. Superseded by v0.2.
## 08 Playmaking v0.1
[First research model](research_qa/skill_grades/CHECKPOINT_20261213_PLAYMAKING.md) combines assist history, linked destinations and eight Synergy passing routes. [Provisionally locked after role review](research_qa/skill_grades/CHECKPOINT_20261213_PLAYMAKING_LOCK.md).
## 07 Shot Creation v0.2
[Provisional development lock](research_qa/skill_grades/CHECKPOINT_20261213_CREATION_V02.md) supersedes v0.1. All 5,587 scored. Comprehensive validation after skill 20.
## 07 Shot Creation v0.1
[First research model](research_qa/skill_grades/CHECKPOINT_20261213_CREATION.md) estimates self-generated attempts per 40. Skills 01–06 provisionally locked at the six-grade comparison versions for development. Comprehensive validation deferred until all 20 are built.
## Six-grade Synergy comparison
[Research candidates and validation](research_qa/skill_grades/CHECKPOINT_20261213_SYNERGY_PASS.md) at 4ea4211. All 5,587 profiles scored. Retain prior versions pending independent follow-up.
## 05 Shot Making v0.2
[Synergy context and dated comparison](research_qa/skill_grades/CHECKPOINT_20261213_SHOT_MAKING_V02.md). Adjust v0.1 expected points with creation, assisted, contest and play-type counts. Experimental. Do not stack with overlapping grades.
## 04 Midrange and Touch v0.2
[Research version and validation](research_qa/skill_grades/CHECKPOINT_20261213_MIDRANGE_V02.md). Historical shooting prior, common zone mix and separate zone forecasts. Limited separation. Require independent future calibration before release.
## 03 Finishing and 06 Rim Pressure v0.2
[Research lock and reproducible diagnostics](research_qa/skill_grades/CHECKPOINT_20261213_RIM_V02.md). Role-specific rim conversion and matched rim attempts per 40. Retain evidence flags and v0.1 comparators. No production approval.


## Objective
Build interpretable skill-specific 0–100 grades for recruiting, then player archetypes, then roster construction applications. Use data already in the site or automatically refreshed. National percentile is separate from the grade; Skill Grades are exclusively DI; DII remains independent. Missing evidence is not a zero grade.

## First two models (v0.1)
- 3PT Shooting: existing career/FT-adjusted shooting forecast, minimum 10 effective 3PA; confidence based on effective attempts.
- 3PT Threat: projected attempts per 40 × stabilized shooting ability (predicted makes per 40). Provisional historical shrinkage: 100-minute returning/50-minute newcomer prior; historical rate alone when current minutes absent. Require 50 current minutes or 100 effective historical minutes. Production/involvement proxy, not directly measured defensive gravity.
- Scale: fixed reference quantile knots from 2024–25 forecast distributions; freeze learned anchors privately before live publishing. Reliability estimates are internal only. Avoid double-counting Synergy/PBP; add contextual measures only with defensible denominators.
- Existing implementation: research branch research-skill-grades-20261212, entrypoint shooting_grades_v01.cjs, implementation commit 3420b2ed15f5150b83793e942b7005ad1519c7b7.

## v0.2 context pilot
- [Checkpoint 9](research_qa/skill_grades/CHECKPOINT_20261212_SHOOTING_V02.md): implemented `shooting_grades_v02.cjs` (commit 5e5b887601930632a2d9646b21e5e36f705a2791). Reconciled PBP zone mix replaces current 3PM evidence for equal-count profiles; no duplicated attempts. Threat uses standardized ability × projected attempts/40, with independent ability and volume evidence labels. Synergy creation splits are descriptive only pending semantics and predictive validation. Provisional tail refinement, not a final calibrated scale.
- National ESPN coverage unchanged (3,406 Shooting / 4,173 Threat); 100s 25→10 / 43→17. Four PBP shards (68 corrected profiles) and national three-report Synergy evidence (3,494 profiles) reviewed separately. Nine synthetic assertions passed. Full integrated national run and independent holdout unverified; keep v0.1 comparator. See checkpoint for reproduction and caveats.

## v0.3 initial Synergy context candidate
- [Checkpoint](research_qa/skill_grades/CHECKPOINT_20261212_SHOOTING_V03.md): `shooting_grades_v03.cjs` (f8ed48eeadcd3185c11b486d508584c7d8911078). Creation and contest split conversion now changes both candidate grades when complete counts reconcile to ESPN and leave-athlete-out peer benchmarks are available. Nested versus exclusive contest candidates kept separate. Average alternative family corrections rather than sum; preserve history, FT, eligibility, anchors and v0.2 fallback.
- Threat uses context-adjusted shooting credibility × projected attempts/40, with contextual attempts and credible makes/40 separately; no independently fitted versatility coefficient. Strict gate, 100-peer-attempt minimum and equal-family ensemble provisional. Arithmetic alone does not verify report semantics.
- 14 synthetic assertions passed; national coverage and actual grade changes unverified. Run in coding workspace with aggregate stdout before moving to Finishing; historical context holdout remains a release gate.

## v0.3 national validation (superseded candidate)
- [Validation checkpoint](research_qa/skill_grades/CHECKPOINT_20261212_SHOOTING_V03_VALIDATION.md): revised implementation 3991a95129d60179b519b7346e6f00d6a6531eb6. Use individually compatible partial Synergy splits as alternative marginal corrections when a full partition cannot be established, never add overlapping attempts. Same-report leave-athlete-out peer benchmarks, existing posterior and grade gates.
- National ESPN + all seven Synergy reports: 3,499 profiles adjusted; 18 synthetic tests passed. 1,445 Shooting / 220 Threat grade changes, all downward; maximum changes 3/1. Directional calibration diagnostic failed; do not approve candidate. PBP excluded from comparator and candidate; independent context holdout and versatility coefficient remain outstanding.
- Recalibration completed in v0.4 below.

## v0.4 within-player marginal difficulty (comparator)
- [Checkpoint](research_qa/skill_grades/CHECKPOINT_20261212_SHOOTING_V04.md): `shooting_grades_v04.cjs` (2df47e2ab87922f98384fa1b4c1e50dea0668348). Within-player report vs complement contrast, matched peer reference mix, leave-athlete-out and overlap-safe averaging. Same prior, gates and grading anchors; fixed previous one-way directional bias without forcing symmetry.
- Same-input national comparison: 3,499 profiles adjusted; Shooting 189 up/322 down, Threat 24 up/41 down vs v0.2; 22 synthetic tests passed. Contest nesting contradicted; report semantics and predictive value unresolved. No PBP in this national comparison; not approved for production.
- Integrated comparison completed 2026-12-13. See latest checkpoint above. See v0.5 above. Historical context validation and report semantics remain release gates.

## Recorded first-run evidence
25,553 source rows; 25,457 retained; 5,587 roster keys; 3,406 Shooting grades; 4,173 Threat grades; 3,304 both. Bounds, identity uniqueness, null handling, evidence thresholds and probability sanity assertions passed in a JS isolate. National run reproduced in connected JS isolate. Node review CLI synthetic tests passed; full standalone national CLI still untested. 25 Shooting and 43 Threat grades capped at 100. Historical holdout results are reused, not fresh independent validation. No competition adjustment or standardized shot mix yet.

## Approved 20 skills
Recovered from the prior approved research plan on 2026-12-12. This is the category list, not a requirement to implement in strictly numbered order. Only grades 1–2 have experimental grade models.

1. 3PT Shooting
2. 3PT Threat
3. Finishing
4. Midrange & Touch
5. Shot Making
6. Rim Pressure
7. Shot Creation
8. Playmaking
9. Shot Selection
10. Decision Making
11. Ball Security
12. Off-Ball Offense
13. Screening & Rolling
14. Post Scoring
15. Perimeter Defense
16. Interior Defense
17. Rim Protection
18. Defensive Disruption
19. Offensive Rebounding
20. Defensive Rebounding

## Delivery order
1. DONE: national review of first two experimental grades.
2. DONE (pilot): targeted Shooting/Threat v0.2 refinement; independent holdout remains a release gate.
   DONE (candidate): v0.3 Synergy adjustment implementation. DONE: v0.4 marginal reference recalibration. DONE: integrated national comparison. Finishing and Rim Pressure v0.2 finalized for research. Midrange and Touch v0.2 research version complete. Shot Making v0.2 implemented. NEXT: additional dated validation. No frontend now.
3. Develop and validate all remaining skill models, then national calibration and coach review. Prioritize implementation, not new infrastructure.
4. Only after skill model development, integrate Skill Grades and automatic updates using the existing site/pipeline, with explicit approval before production. Then develop archetypes and team-building applications.

## Research references — recovered and preserved
- [Research methods](research_qa/skill_grades/RESEARCH_METHODS.md): all 20 skill definitions, five families, candidate subskills, modeling rules, empirical findings, source caveats, reference links and future design.
- [Original metric dictionary](research_qa/skill_grades/phase1_research/metric_dictionary.csv): 74 rows with exact sources/fields/denominators/roles/QA. Filter by skill_id before reading; do not dump entire file in chat.
- [Original research package](research_qa/skill_grades/phase1_research/README.md): all seven files reproduced byte-for-byte including inventory, persistence, translation, shooting holdout and historical study code. Old status in this archive is historical.
- [Recovery checkpoint](research_qa/skill_grades/CHECKPOINT_20261212_RESEARCH_RECOVERY.md) records exact file hashes and current next task. [Research directory](research_qa/skill_grades/) preserves prior national source and modeling QA. Read relevant sections only.

No production changes until approved. Do not publish proprietary data, private learned parameters or staff/player-level research exports in the public repository.
