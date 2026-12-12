# Skill Grades development checkpoint 2 — December 12, 2026

Scope: isolated DI research only. Same production baseline f83b6961d06270bcdd20068c131fa5a612df60ce and Synergy snapshot e4d71d726cb5a88cef166ea96064e8c9bde6547c. No production source, workflow, website, staff data, or public feed changes.

## Identity reconciliation
Added team_aliases.cjs: 55 explicit season-2027 Synergy team names mapped to ESPN team IDs using roster labels and corroborating names. No fuzzy player matching. Tested on ten representative national reports using the same retrieved rows before and after: 43,284 report rows, 35,981 exact matches before, 42,494 after (83.13% to 98.17%); counts are report-row observations, not unique players. Remaining records must be reconciled with website player alias rules, jersey evidence, and duplicates. Actual website ZIP and player alias map were not available in this session; crosswalk is a new research-only map, not a replacement for site rules. Re-run all 56 reports with aliasIndex before certifying national identity coverage.

## Source integrity
Recalculated Git blob SHA-1 over decoded base64 bytes (including Git blob length header), matched advertised blob hashes for all 9 shooting reports and roster. Prior text-retrieval inconsistency in Off the Dribble is resolved for this pinned blob: verified first row has 48 two-point makes + 52 misses = 100 attempts. The prior 48 misses reading was not the verified file content. All nine reports pass the implemented arithmetic checks in the byte-verified rerun. This does not validate metric semantics, all 56 reports, event overlap, or freshness. No clean local Git checkout was possible (network DNS unavailable).

## PBP extraction
Added pbp_extract.cjs: reads the existing published shot, on/off and positions manifests plus 128 shards of each type. Uses DI roster athlete/team membership, season and shard validation, count-backed six shot zones, combined short-paint + midrange, rim and 3PT conversion/attempt counts and assisted-make share. Unknown zero-opportunity rates remain null. Descriptive on/off only; no causal claims. Heuristic positions require single-team identity and matching on/off coverage. Sparse unverified fields stay null. No new raw downloads or production dependencies. CLI writes JSON to stdout; do not commit generated player data.
- Source manifest: 1,682/1,724 verified shot games, 1,367/1,724 verified five-player games.
- Four sampled shard indices 0,1,64,127 across all three feeds, 12 files; 148 distinct athlete/team output keys, 5,140 accepted shot rows, 136 shot keys, 147 on/off keys, 115 position keys. Four synthetic tests passed. Not a national extraction run. No standalone CLI execution or independent hash verification of sampled PBP shards. Player game coverage and count totals still need ESPN comparison; duplicate event IDs unavailable in published shot tuples.
- CLI: node research_qa/skill_grades/pbp_extract.cjs --self-test
- CLI: node research_qa/skill_grades/pbp_extract.cjs . data/roster_2027_advanced.json 2027 > /tmp/skill-pbp.json

## Next gates
1. Verify remaining 47 Synergy report blobs and use alias crosswalk on all 56; reconcile unresolved player aliases/jerseys from site mapping, duplicate IDs and opportunities. Confirm freshness and rollovers. Construct field-level Synergy extraction with explicit denominators and overlapping report families.
2. Run national PBP extraction across all 384 shards, compare player-level and game-level counts against ESPN; verify actual sparse-key semantics, lineup stint availability, position schema. No raw on/off as an adjusted defense grade.
3. Join ESPN, Synergy, PBP by season + athlete + team with explicit source coverage, preserve history and zero vs unavailable. No DII grades.
4. Fit first two models: 3PT Shooting (ability) and 3PT Threat (volume/spacing proxy); time-forward validation, uncertainty, and evidence of incremental predictive value. No grades yet and no model weight decisions.
No PR, merge, deployment, or changes to existing scripts or scheduled jobs.
