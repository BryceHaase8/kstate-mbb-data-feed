# Skill Grades — methodology and implementation status
Updated 2026-12-12. The current first-grade models are experimental, not production-approved. Read the [latest research checkpoint](research_qa/skill_grades/CHECKPOINT_20261212_GRADE_REVIEW.md) for details and limitations.

## Objective
Build interpretable skill-specific 0–100 grades for recruiting, then player archetypes, then roster construction applications. Use data already in the site or automatically refreshed. National percentile is separate from the grade; no grades for DII until appropriate coverage/methodology exists. Missing evidence is not a zero grade.

## First two models (v0.1)
- 3PT Shooting: existing career/FT-adjusted shooting forecast, minimum 10 effective 3PA; confidence based on effective attempts.
- 3PT Threat: projected attempts per 40 × stabilized shooting ability (predicted makes per 40). Provisional historical shrinkage: 100-minute returning/50-minute newcomer prior; historical rate alone when current minutes absent. Require 50 current minutes or 100 effective historical minutes. Production/involvement proxy, not directly measured defensive gravity.
- Scale: fixed reference quantile knots from 2024–25 forecast distributions; freeze learned anchors privately before live publishing. Confidence labels are heuristic. Avoid double-counting Synergy/PBP; add contextual measures only with defensible denominators.
- Existing implementation: research branch research-skill-grades-20261212, entrypoint shooting_grades_v01.cjs, implementation commit 3420b2ed15f5150b83793e942b7005ad1519c7b7.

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
2. NEXT: Refine the first two experimental grades with verified Synergy/PBP context where defensible, evidence credibility, competition context and upper-tail calibration; validate targeted changes against the existing baseline. Then build Finishing and Rim Pressure using the same framework. Continue developing the remaining 18 grades before website integration; do not begin frontend work now.
3. Develop and validate all remaining skill models, then national calibration and coach review. Prioritize implementation, not new infrastructure.
4. Only after skill model development, integrate Skill Grades and automatic updates using the existing site/pipeline, with explicit approval before production. Then develop archetypes and team-building applications.

## Research references
The [research directory](research_qa/skill_grades/) preserves the national ESPN, Synergy, PBP, identity, unified extraction and historical modeling checkpoints and QA. The original comprehensive research document and full candidate-metric specifications were not located in this branch; recover them from the original research artifacts rather than inventing methodology. Do not publish proprietary inputs or private model parameters.

No production changes until approved. Do not publish proprietary data, private learned parameters or staff/player-level research exports in the public repository.
