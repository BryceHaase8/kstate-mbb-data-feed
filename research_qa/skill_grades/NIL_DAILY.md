# V5.5 daily release rehearsal • December 19, 2026

Research branch stock-valuation-pilot from ba3dd13. [Frozen comparison and model](NIL_STAGE.md). Main 65df17c still has verified games through Dec 18 only. These are operational tests using overlapping historical data. No independent accuracy result, no live changes.

## Private replay

Use Python with assertions enabled and one OpenMP and BLAS thread. Put the trusted scripts/nil_model directory from c4e5b3b on PYTHONPATH for validate_publish and record_stock_history. Use nil_daily_shadow.py OUT SEED PAST STOCK SNAP16 SNAP17 SNAP18 SNAP19. SEED is the public directory from 7e9d0d1 with the original model and stock_watch. PAST and STOCK match the [pilot](NIL_PILOT.md). Each snapshot root needs public/portal_game_logs_2027 and copies of public/nil_estimation_model_2027.json and its .manifest.json named nil.json and audit.json. Use 84e6b52, 045dad9, 34113f7 and ab341b1 respectively.

Each date produces a new private directory with candidate feed, audit, history and shadow_state.json. Never publish state. Source prices stay separate. Repeated dates, stale input, coverage loss, incompatible releases and missing state fail closed. Keep the previous complete directory on failure. The local directory rename does not perform network publication. Replay uses one final snapshot per day. Intraday replacements and live scheduling remain untested.

## Checks

- All four dates passed production price validation and history recording with 12,745 rows, unchanged aggregate dollars, preserved earlier prices and one transition on Dec 16. Adjustments numbered 2,572 / 2,571 / 2,572 / 2,573. Final bundle matched an independent rebuild from saved panels byte for byte.
- Run check_nil_recovery.py SNAP19 OUT/2026-12-18 OUT/2026-12-19. Stale date, missing panel coverage, interruption after history write, exact retry and duplicate destination checks passed. Four test_nil_stage unit tests passed.
- Local check_nil_site.cjs with each candidate directory and corresponding upstream nil.json matched all changed rows. Daily comparisons resumed Dec 17 with 12,745 current and prior prices checked per day. Week and month showed recalibration. Season was available. Same mocked dependencies as the staging test.
- Unchanged appearance sets and upstream prices do not guarantee a fixed candidate. Five active players left the role-jump group when team games changed, and three transitioned to inactive pricing. Largest absolute change across those eight cases was $3,438. Unchanged group, team, active status, games and upstream price retain the previous candidate. No tuning on these cases.
- The operational replay launches Dec 16. It must not replace the original frozen evaluation path. Production needs a separate upstream run, private state storage, a user-facing calibration explanation and coordinated publication. No confirmed transaction labels.

Next task — run the original nil_stage.py comparison with the frozen Dec 19 inputs and verified Dec 20–24 outcomes before deciding on production.
