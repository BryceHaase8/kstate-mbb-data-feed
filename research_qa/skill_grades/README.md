# DI Skill Grades — isolated research foundation

Development order: Skill Grades (20 categories), then archetypes, then team building. No DII grades. No grades or production feed are published by this prototype.

## Run from repository root (Node.js 18+)
```sh
node research_qa/skill_grades/extract.cjs --self-test
node research_qa/skill_grades/extract.cjs data/current_player_season_stats.csv data/roster_2027_advanced.json 2027 > /tmp/skill-metrics.json
```
Inputs are the existing automated ESPN statistics and DI roster snapshots. Use an explicit season and a matching roster snapshot. The script does not download or write inputs, change any existing production files or invoke workflows. Do not commit generated player-level output. Stats rows alone are not roster membership.

## Current scope
Extract raw count-backed ESPN indicators (3PT/FT conversion, attempt share, attempts per 40, counting rates) for current DI roster identities plus their historical season/team rows. Preserve season/team grain; no aggregation of transfer splits until overlap is resolved. Per-40 measures are not possession-adjusted. Missing/invalid values remain null; duplicate identity keys are quarantined entirely. Coverage reports count roster keys with no current stats. This is not a skill grading model or eligibility determination. It does not read staff sheets.

## Next gates
1. Run against the complete pinned national feed; reconcile all gaps and invalid arithmetic. Verify current roster identities, including multi-team and no-game players.
2. Add Synergy report validation and identity mapping using the existing site rules, not fuzzy first-match. Verify source freshness, exact denominators, overlaps and all 56 report schemas. Do not commit raw exports or staff data to this public repository.
3. Add verified shot and lineup PBP coverage; keep raw on/off separate from adjusted estimates.
4. Train/test shooting and threat foundations with time-forward holdouts, then other foundational grades. No fixed weights or final scales yet.
5. Only after validation and explicit approval, publish a new isolated feed and integrate the website. No edits to existing Impact, NIL, Stock Watch, DII or scheduled workflows.

## Validation performed at initial commit
8 synthetic assertions passed. Read a pinned 99-row ESPN CSV sample and complete roster from main f83b6961d06270bcdd20068c131fa5a612df60ce; the first sample is historical, not national current-season QA. Full national extraction and Synergy/PBP joining remain outstanding.

## Current source of truth
Read the research branch root [PROJECT_STATUS.md](../../PROJECT_STATUS.md) and [SKILL_GRADES.md](../../SKILL_GRADES.md). [RESEARCH_METHODS.md](RESEARCH_METHODS.md) preserves definitions and evidence. The exact original seven-file Phase 1 package is under [phase1_research/](phase1_research/). The initial scope/gates above are historical.
