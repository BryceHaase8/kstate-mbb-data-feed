# PBP recovery audit — 2026-12-23
Read-only audit branch, no production changes or recovery writes.
Exact collector run: https://github.com/BryceHaase8/kstate-mbb-data-feed/actions/runs/51377184779 (success). Initial direct API run: https://github.com/BryceHaase8/kstate-mbb-data-feed/actions/runs/51376812063. Direct API normalization failed 4 of 8 verified controls; use the hoopR comparison for conclusions.
Sample: all 7 missing archives, deterministic random 20 of 46 rejected shot games, 20 of 343 rejected lineup games and 8 of 1500 fully verified controls, games through December 15. All 55 evaluated using same collector normalization, same archived box references and existing validators.
- Missing: 0/7 recovered; no plays returned.
- Rejected shots: 1/20 recovered, 2/20 had changed content.
- Rejected lineup: 0/20 recovered, 1/20 changed content.
- Controls: 8/8 identical ordered relevant events and passed both validators.
- All problem cases: 1/47 recovered a previously missing component, 3/47 had changed content. No newly verified lineup games.
- Game 401918995, Nov 21: 408 -> 497 plays; 89 additions, no removed relevant events. Shots now pass exact box validation, lineup remains rejected for unmatched substitution IDs.
- One archived lineup-rejected game has a previously verified shot component but current old-PBP replay fails shots (19/20 old and new pass); do not overwrite verified components.
Recommendation (not implemented): separate bounded morning recovery audit, report-only first, no regular workflow changes. If later approved for publishing, preserve all existing verified components, stage validated improvements only, use source revision checks and non-force push to avoid concurrent writes, no changes to box scores/NIL or statistical methodology. Downstream compact feed and skill/role refresh consistency must be validated before production recovery. One sample establishes that corrections exist, not a daily recovery probability.
