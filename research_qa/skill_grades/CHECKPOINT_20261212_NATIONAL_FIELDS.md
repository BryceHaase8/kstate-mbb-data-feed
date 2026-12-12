# Skill Grades checkpoint 4 — December 12, 2026

Research only; no publication, production edits, workflow changes, merge or Netlify deployment.

## Completed field extraction
Pinned ESPN/roster/PBP source f83b6961d06270bcdd20068c131fa5a612df60ce; Synergy e4d71d726cb5a88cef166ea96064e8c9bde6547c. Executed existing Synergy extraction module across every one of 56 reports using GitHub connector and recomputed Git blob hashes before parsing. Six FIELD_EXTRACTION_*_QA_20261212.json files contain individual report counts and source hashes.
- 189,427 total rows, 181,963 retained (96.06%), 3,419 unresolved/ambiguous identities, 26 duplicate rows, 4,019 excluded for missing/zero opportunity after identity and duplicate gates, zero invalid opportunity or invalid field flags under implemented checks. Prior audit counted 4,118 missing denominator rows before overlapping gates; these are different counts. Report rows not unique athletes or independent events.
- Retained by family: shooting 36,364; play types 32,289; handler 32,547; screener/drives 31,374; post 17,951; defense 31,438. Field definitions, units, contest overlap, individual aliases, defensive attribution and freshness still require review. Raw exports and player-level evidence not committed.

## Reproducible national audit runner
national_run.cjs reads Git objects directly from the two pinned commits, hashes native bytes, runs all existing extractors, joins in memory and emits aggregate QA to stdout. Separates 2PM/2P misses/3PM/3P misses for subset reconciliation, coverage by minutes, and game/minute review flags. No automatic release approval or output feed. Locally passed 12 synthetic assertions and native Git blob fixture; committed blob d9aaaf4d929337c7fca6bf853b4de62e6c813eb1 verified equal to tested local file. Full native end-to-end execution still blocked by local DNS resolution for github.com. Connector limits prevent a single national PBP batch. Two more actual PBP shard triplets, indices 25 and 93, were byte verified and extracted (84 roster keys, 3,002 accepted shots, 84 on/off keys, 70 position keys, no rejected rows in those samples); not a full national run. Previously sampled indices 0,1,39,64,127 are distinct; total 7 sampled triplets (21/384 files across checkpoints; shard 39 was an integration smoke sample).
- Run in network-enabled environment with the data-feed research branch and a local Synergy clone containing pinned commit:
  node research_qa/skill_grades/national_run.cjs --self-test
  node research_qa/skill_grades/national_run.cjs . /path/to/synergy-data-feed > /tmp/skill-national-qa.json
- Review full aggregate QA; no raw player data publication. Remaining: national PBP extraction and game-level reconciliation, identity/semantic review, freshness, benchmark calibration.

## Expanded historical shooting/threat research
shooting_threat_backtest.py was executed locally on attached five Torvik seasons 2022–26. Training transitions end 2023–24; validation ending 2025 selects ridge alpha from 1,10,100,1000; test ending 2026. At least 100 minutes both seasons; no minimum prior 3PA. Shooting targets require at least one next-season attempt; threat rate includes zero attempts. Cumulative career evidence is limited to available seasons through prior season. Not a prospective untouched project-wide holdout (2026 was used in earlier research), no game-level/in-season, competition or shot-quality adjustment, no true gravity measure; illustrative smoothing and prior season/career inputs require ESPN definition alignment. No fitted weights or real grades published.
- 2,152 heldout pairs for 3PA per 40; 140 have zero next-season attempts. 2,012 heldout pairs for 3PT%; 911 prior 0–49 3PA; 1,006 transfers.
- Shooting MAE in percentage points: raw prior (pooled if zero) 9.633; pooled 7.549; career shrink 7.454; multi-input ridge 6.898. Transfers: 9.299, 7.494, 7.436, 6.861. Prior 0–49: 14.470, 10.885, 10.721, 9.726.
- Threat volume proxy MAE in 3PA/40: pooled 2.458; raw prior rate 1.169; career rate 1.166; multi-input ridge 1.056. Transfers: 2.522, 1.284, 1.258, 1.171. Prior 0–49: 2.504, 1.002, 0.967, 0.907.
- These are provisional forecasting benchmarks, not final Skill Grades; uncertainty and stable fixed scale still outstanding. Synergy incremental predictive value untested. Historical Torvik files are training inputs only, not recurring production dependencies.

Next gate: complete the pinned national PBP and unified QA run before current-player grading; review unresolved identities and denominator semantics, validate ESPN equivalence, then build in-season Bayesian shooting ability and distinct threat/spacing proxy with fixed calibration and coach review. No DII grades; no changes to NIL, Impact or Stock Watch.
