# Pinned national ESPN extraction — 2026-12-12

- Source revision: f83b6961d06270bcdd20068c131fa5a612df60ce
- Extractor revision: ce4ddd45fc61ad988c1beadf0d3cd8765dd45580
- Source: data/current_player_season_stats.csv (25,553 rows); data/roster_2027_advanced.json (5,587 roster keys and athlete IDs).
- Source season counts: 2023: 5,102; 2024: 5,063; 2025: 5,119; 2026: 5,019; 2027: 5,250.
- Full extraction: 5,221 current-season rows; 6,410 historical rows; 13,922 rows excluded by current roster identity gate (29 current-season records, 13,893 historical records). 366 current roster keys have no exact current-season statistics match. These are coverage differences, not confirmed identity errors; reconcile before release.
- Duplicate retained identity keys: 0. No invalid/missing count or minutes flags in retained rows under the current checks.
- Current rows with usable rates: three_pct 4,322; ft_pct 4,443; three_attempt_share 5,052; three_pa_per40 5,205; oreb_per40 5,205; dreb_per40 5,205; ast_per40 5,205; tov_per40 5,205.
- Re-executed committed extraction functions in a JavaScript isolate with complete pinned inputs. Eight synthetic assertions passed. Node CLI wrapper has not independently run in a checkout.
- No player-level output, grades, model weights, Synergy export data or staff data committed. No live publishing or workflow changes.

## Release blockers
- Reconcile current roster/stats identity gaps and confirm roster source refresh semantics. Do not treat unmatched roster or no minutes as poor skill.
- Preserve raw counts and season/team keys; check whether any historical team splits overlap before pooling.
- Add Synergy identities, season/freshness gates and per-report denominator/count QA, then shot and lineup PBP. No new recurring manual input.
- Model training, time-forward validation and historical scale calibration are separate gates. All 20 proposed categories remain in scope; DII stays out.
