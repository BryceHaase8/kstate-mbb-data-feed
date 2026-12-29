# PBP Recovery V2.0 — production integration candidate
Dec 29, 2026. Branch integration/pbp-recovery-v2-20261229; base eb5e381dc7853079cc5c3084e3dfea774dd42697; research checkpoint research/pbp-recovery-v2-20261229 at 7b04ec7e4351e3241cc3171384ea910d01103f74, path research_qa/pbp_recovery/CHECKPOINT.md.

Phases 1–5 complete. Phase 5 run 52581982886 reproduced 111,900/111,900 published grade values, 5,595/5,595 Possession Battle scores, all 3 public aggregates, restored 13 held position profiles, 7/7 tests. +35 shots, +60 complete lineups, +211 position games. Metric replay additions +176 rim, +170 disruption, +156 offensive rebounds, +153 defensive rebounds, +81 possession. 3,766 grade profiles changed in shadow. Existing tolerance and model calibration unchanged.

## Publisher integration verified
Run 52586288741 success: 7 existing + 14 new tests, exact deterministic two-stage output, +35/+60/+211 games, 13 prior position records retained, zero lost positions, exact five metric replay counts. Strict cache untouched.

## Daily model integration verified
Run 52589759125 success. Exact original grade and possession controls; exact research candidate changes (3,766 Skill Grade profiles, 1,534 Possession Battle profiles). Both pinned daily entrypoints worked with matched recovery provenance and historical calibration unchanged.

## Downstream integration verified
Run 52596757799 success: exact published controls for Profiles, System Fit and Roster Value; candidate 66 trait changes (no position/archetype changes), 1,215 System Fit changes (21 >=5, max 8), all 4,719 Roster Value players and all price/impact/slot/cost outputs unchanged. Staff positions untouched.

## Coordinated release rehearsal
Current milestone: immutable versioned bundle of all three PBP shards, five analytical outputs and sidecars, exact source pins/file hashes/evidence index. Local Git commit/ref compare-and-swap only (pbp-shadow); no remote push or production readers changed. Same-date revision requires explicit approval, parent/source matches and full bundle verification. Future source corrections changing or removing accepted strict/recovered evidence fail closed and retain entire prior release. This is deliberate hold protection, not yet an automatically re-certified incremental merge. 11 unit cases and full-chain local publication rehearsal pending; even an identical retry must match live input pins. No private outputs uploaded; aggregate summary only. Current main advanced via unrelated DII refresh 75b4be24ae9d222cc2bc1e8268e12841d597ab87; preserve it when preparing real rollout.
Exact next task: verify rehearsal results, then implement actual production source selection, persistent versioned release storage/reader activation and daily automation with fresh-day validation; reconcile any corrected recovered games independently rather than auto-accepting changes. No merge/deploy without approval.
