# K-State Skill Grades — Phase 1 research checkpoint, December 12, 2026

Scope: Division I only. Skill Grades first; archetypes second; team building third. No live website, repository, staff sheet, or deployment changes. No production grades or final weights.

## Files
- metric_dictionary.csv: 74 candidate metric entries across all 20 proposed grades. Status is research readiness, not validation or release approval. Source reference points to representative report when several are listed. Named zones are semantic labels, to be mapped to actual shard encoding during implementation.
- synergy_report_inventory.csv: all 56 source paths mapped by the supplied website's synergy-data.js. This is a configuration inventory, not a complete live row audit.
- persistence.csv: 14 metrics, Pearson correlations for same-school, changed-school and all qualifying consecutive seasons.
- translation.csv: descriptive percentage-point changes, including conference tier and schedule-strength shifts. Major conferences defined ACC, B10, B12, BE, SEC plus P12 through 2023–24. SOS thresholds ±0.15 are exploratory, not established penalties.
- shooting_holdout.csv: next-season 3PT% prediction on the 2025–26 holdout.
- historical_study.py: reproducible offline analysis (Python, pandas, NumPy, scikit-learn). Run with directory containing original 10 historical CSVs; outputs written alongside script. Does not call live data or modify inputs.

## Live source observations
- Website: Portal_V8_DII_Synergy_Consistent_Percentiles_TEST_2026-12-11(1).zip (399 entries). Main source URLs in data/factual-config.js, synergy-worker.js; PBP schemas and limitations in research/shot-charts.js and research/onoff.js.
- ESPN factual QA: https://github.com/BryceHaase8/kstate-mbb-data-feed/blob/main/public/portal_factual_qa.json — generated 2026-12-12 15:53:54 UTC, PASS; 5,250 current player-season records, 365 teams with games; stats records are not current roster membership.
- Synergy observed refresh: https://github.com/BryceHaase8/synergy-data-feed/commit/e4d71d726cb5a88cef166ea96064e8c9bde6547c — Dec 11 14:10:40 UTC, 98 changed files. Daily schedule execution today not independently verified. Current worker hard-codes season 2027 and uses season-specific aliases; future season rollover needs explicit handling. Source headers sampled, not complete row QA. One sampled off-dribble row had inconsistent 2PT makes/misses/attempts/percentage; reject inconsistent field combinations until verified. SSQ and SSM are unverified semantics.
- Shot/On-Off/Position manifests: 1,724 source games, 1,682 verified shot games, 1,367 verified five-player games. Partial coverage; no explicit publication timestamp established. On/off is descriptive, position estimates heuristic, no direct defender tracking. See dictionary for exact manifest URLs.
- Bundled current shot benchmarks are snapshots; not a production dependency. Derive fresh reference populations from validated raw counts or use fixed versioned historical training benchmarks. No manual recurring imports required; historical datasets can be versioned training artifacts.

## Historical limitations
25,094 player-season records, all exact team matches; 6,651 qualifying consecutive pairs, 4,045 distinct player IDs, 2,443 changed schools. Explicit eligibility GP >= 15 and GP * mp >= 300 in both seasons. Shooting metrics require 50 attempts in both seasons, selecting returning active players. Earlier exploratory discussion reported a different sample count; use this reproducible definition going forward. Translation statistics are not causal; role, selection, development and destination confound them. Training transitions end 2023–25; heldout ends 2026; pooled mean and ridge fit on train only. The shrinkage prior strength and ridge alpha were illustrative, not optimized; no independent repeated holdout yet. No historical Synergy model validation completed. ESPN and Torvik statistical definitions must be aligned and validated before transferring weights. Future tests must include low-volume players, rookies, role shifts and data outages.

## Next research gate
1. Implement an offline athlete ID + season + team keyed feature extract using current approved feeds. Pin source snapshots and validate denominators, count arithmetic, overlap and coverage; no missing=zero assumption. Compare reported Synergy totals with relevant raw count definitions. Check freshness, season rollover, mapping and duplication.
2. Test shooting/threat/finishing/midrange/ball security/rebounding foundations against historical ESPN/PBP and time-forward holdouts; add Synergy only where its incremental value is validated, or mark provisional when historical archive unavailable.
3. Prototype remaining offensive grades; investigate defense using available verified lineup stints (aggregate player on/off alone is insufficient). Keep Decision Making experimental and Screening & Rolling limited to Roll & Pop Effectiveness until film evidence exists.
4. Calibrate historical absolute ability scale and separate national/position percentiles. Include sample/uncertainty and source coverage, preserve last validated output with stale status on failed refresh. Publish a new isolated DI-only feed only after offline QA and explicit approval; existing NIL/Impact/DII untouched.
5. Archetypes use validated skills plus separate role/tendency data; team building follows validation of lineup complementarity, not raw grade averages.
