# PBP Recovery V2.0 — production integration candidate
Dec 29, 2026. Branch integration/pbp-recovery-v2-20261229; base eb5e381dc7853079cc5c3084e3dfea774dd42697; research checkpoint research/pbp-recovery-v2-20261229 at 7b04ec7e4351e3241cc3171384ea910d01103f74, path research_qa/pbp_recovery/CHECKPOINT.md.

Phases 1–5 complete. Phase 5 run 52581982886 reproduced 111,900/111,900 published grade values, 5,595/5,595 Possession Battle scores, all 3 public aggregates, restored 13 held position profiles, 7/7 tests. +35 shots, +60 complete lineups, +211 position games. Metric replay additions +176 rim, +170 disruption, +156 offensive rebounds, +153 defensive rebounds, +81 possession. 3,766 grade profiles changed in shadow. Existing tolerance and model calibration unchanged.

## Publisher integration verified
Run 52586288741 success: 7 existing + 14 new tests, exact deterministic two-stage output, +35/+60/+211 games, 13 prior position records retained, zero lost positions, exact five metric replay counts. Strict cache untouched.

## Daily model integration verified
Run 52589759125 success. Exact original grade and possession controls; exact research candidate changes (3,766 Skill Grade profiles, 1,534 Possession Battle profiles). Both pinned daily entrypoints worked with matched recovery provenance and historical calibration unchanged.

## Downstream integration verified
Run 52596757799 success: exact published controls for Profiles, System Fit and Roster Value; candidate 66 trait changes (no position/archetype changes), 1,215 System Fit changes (21 >=5, max 8), all 4,719 Roster Value players and all price/impact/slot/cost outputs unchanged. Staff positions untouched.

## Coordinated release rehearsal verified
Run 52600903583 success: 11 unit tests, 12 local publication cases, 608 immutable bundle files, 2,187 strict and 213 sidecar records. Same-date approval, input checks, rollback/retention, partial and concurrent writer protections verified.

## Scheduled TEST pipeline candidate
Dec 29: live source selector pins actual aligned strict grade/possession/profile/fit/value/stock/impact outputs, exact profile commit sources and prior profile state, and fit UTC-day Synergy snapshot. Existing strict daily workflows remain authoritative. Full strict control parity required, then rebuild recovery, use previous TEST profile state on subsequent matched days and fail closed if any accepted evidence regresses. Complete public-contract payload plus ESPN-only normalized sidecars persist on dedicated pbp-recovery-test-feed ref, not main or skill-grades-feed. Publish job rechecks strict source branch heads and TEST parent, then one lease-guarded push. No private Synergy matrices, staff notes or coefficients included. First integration-branch push tests initial bootstrap on actual current matched sources; later scheduled execution needs explicit merge and PBP_TEST_AUTOMATION=enabled on default branch. Same-date replacement after bootstrap is held; prior-state gap or changed recovered evidence is held for recertification. No production merge/activation or Netlify deployment. Current main 75b4be24ae9d222cc2bc1e8268e12841d597ab87 includes DII refresh; preserve.
Exact next task: inspect live-input TEST build and actual TEST branch publication, then integrate version-pinned site reader with latest verified website TEST successor and verify before approving production automation. Fresh-day incremental and production activation are not yet verified.
