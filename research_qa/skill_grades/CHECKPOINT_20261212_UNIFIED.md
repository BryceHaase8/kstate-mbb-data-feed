# Skill Grades checkpoint 3 — December 12, 2026

Research branch only. Production baseline f83b6961d06270bcdd20068c131fa5a612df60ce; Synergy pinned snapshot e4d71d726cb5a88cef166ea96064e8c9bde6547c. No model grades, no raw player-level output committed, no workflow/website changes.

## National source-byte audit
All 56 reports now verified using decoded Git blob bytes and recomputed SHA-1, and audited with the 55-school crosswalk. 47 additional reports checked in this session. Total 189,427 report rows; 186,008 matched uniquely (98.195%); 3,326 unresolved, 93 ambiguous, 26 duplicate rows; 4,118 missing opportunity denominators; 181,963 usable under the implemented report-level gates. Zero arithmetic flags under those gates. These counts overlap across reports and are NOT distinct athletes. Identity matching is not yet certified at the individual alias/jersey level. Source snapshot freshness not verified for future daily refreshes. No claim of correctness of all outcome definitions.

## Extraction and integration
Added synergy_extract.cjs, with explicitly mapped report opportunity fields, count-backed makes/attempts, reported action rates kept separate and not reconstructed as event counts, overlap policy, null zero-attempt conversion, no rank/percentile/SSQ/SSM features. The reported rate units and specific denominator relationships must be independently confirmed before use. Seven representative reports tested with verified source bytes; 6 synthetic checks passed. Full 56-report field-level run remains outstanding, separate from completed national report audit.

Added unify.cjs, roster-keyed database, season+athlete+team join, current and historical ESPN separate, duplicate and non-roster current keys rejected, source scope/revision and missingness retained, PBP-to-ESPN season shot-count reconciliation flag. No imputation; modelReady=false. 5 synthetic checks passed. Live connector integration smoke test: 205 ESPN current-season CSV lines (204 matched), PBP shard 39 (42 profiles; 1,604 shot events), Assisted Shooting report (4,820 retained records), 4 profiles matched all three sources, 5 compared shot counts (2 exact, 3 partial, 0 exceeding ESPN). These are sample counts, not national coverage. 23 combined synthetic assertions passed across ESPN, Synergy extraction, PBP and unified join. No independent CLI checkout test possible: local DNS fails for github.com.

## Local run sequence (read-only research; output to /tmp)
Use a clean checkout of the research branch and the two pinned source revisions. Do not commit outputs. Use a provenance JSON recording actual revision and scope for each source. The source files on the research branch share the pinned production baseline.
- node research_qa/skill_grades/extract.cjs data/current_player_season_stats.csv data/roster_2027_advanced.json 2027 > /tmp/skill-espn.json
- node research_qa/skill_grades/synergy_extract.cjs /path/to/pinned/synergy data/roster_2027_advanced.json 2027 > /tmp/skill-synergy.json
- node research_qa/skill_grades/pbp_extract.cjs . data/roster_2027_advanced.json 2027 > /tmp/skill-pbp.json
- node research_qa/skill_grades/unify.cjs data/roster_2027_advanced.json /tmp/skill-espn.json /tmp/skill-pbp.json /tmp/skill-synergy.json /tmp/skill-provenance.json > /tmp/skill-unified.json

## Next gate
Run full field-level Synergy extraction and all 384 PBP shards on a clean checkout, reconcile season and game counts with ESPN, resolve individual aliases/duplicate identities using existing website rules (site mapping unavailable here), confirm units/denominators/contest-bin relationships and current scraper freshness. Validate coverage by player and minutes, then fit 3PT Shooting and 3PT Threat with chronological holdouts and uncertainty. No final weights or scores yet. Keep DII, NIL, Impact, Stock Watch and existing production pipelines independent. No PR, merge or deployment.
