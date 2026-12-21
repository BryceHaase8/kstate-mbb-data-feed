# Skill Grades — methodology and implementation status
[Stock Watch V6.0](scripts/nil_model/V60.md) • Daily release and rollback rehearsed December 21, 2026.
Updated 2026-12-12. The current first-grade models are experimental, not production-approved. Read the [latest research checkpoint](https://github.com/BryceHaase8/kstate-mbb-data-feed/blob/research-skill-grades-20261212/research_qa/skill_grades/CHECKPOINT_20261212_FIRST_GRADES.md) for details and limitations.

## Objective
Build interpretable skill-specific 0–100 grades for recruiting, then player archetypes, then roster construction applications. Use data already in the site or automatically refreshed. National percentile is separate from the grade; no grades for DII until appropriate coverage/methodology exists. Missing evidence is not a zero grade.

## First two models (v0.1)
- 3PT Shooting: existing career/FT-adjusted shooting forecast, minimum 10 effective 3PA; confidence based on effective attempts.
- 3PT Threat: projected attempts per 40 × stabilized shooting ability (predicted makes per 40). Provisional historical shrinkage: 100-minute returning/50-minute newcomer prior; historical rate alone when current minutes absent. Require 50 current minutes or 100 effective historical minutes. Production/involvement proxy, not directly measured defensive gravity.
- Scale: fixed reference quantile knots from 2024–25 forecast distributions; freeze learned anchors privately before live publishing. Confidence labels are heuristic. Avoid double-counting Synergy/PBP; add contextual measures only with defensible denominators.
- Existing implementation: research branch research-skill-grades-20261212, entrypoint shooting_grades_v01.cjs, implementation commit 3420b2ed15f5150b83793e942b7005ad1519c7b7.

## Recorded first-run evidence
25,553 source rows; 25,457 retained; 5,587 roster keys; 3,406 Shooting grades; 4,173 Threat grades; 3,304 both. Bounds, identity uniqueness, null handling, evidence thresholds and probability sanity assertions passed in a JS isolate. Standalone Node execution untested. 25 Shooting and 43 Threat grades capped at 100. Historical holdout results are reused, not fresh independent validation. No competition adjustment or standardized shot mix yet.

## Delivery order
1. Review actual national grade distributions and player examples; refine only identified issues (Threat credibility, scale tail, low volume/newcomers). Validate standalone execution.
2. Add these two grades to a test website, with grade, percentile/evidence where useful, and safe missing-data behavior.
3. Integrate automatic updates using the existing pipeline; test coverage and regressions.
4. Expand skills one by one, then archetypes and team-building tools.

No production changes until approved. Do not publish proprietary data, private learned parameters or staff/player-level research exports in the public repository.
