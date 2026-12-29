# PBP Recovery V2.0 — production integration candidate
Dec 29, 2026. Branch integration/pbp-recovery-v2-20261229; base eb5e381dc7853079cc5c3084e3dfea774dd42697; research checkpoint research/pbp-recovery-v2-20261229 at 7b04ec7e4351e3241cc3171384ea910d01103f74, path research_qa/pbp_recovery/CHECKPOINT.md.

Phases 1–5 complete. Phase 5 run 52581982886 reproduced 111,900/111,900 published grade values, 5,595/5,595 Possession Battle scores, all 3 public aggregates, restored 13 held position profiles, 7/7 tests. +35 shots, +60 complete lineups, +211 position games. Metric replay additions +176 rim, +170 disruption, +156 offensive rebounds, +153 defensive rebounds, +81 possession. 3,766 grade profiles changed in shadow. Existing tolerance and model calibration unchanged.

## Publisher integration verified
Run 52586288741 success: 7 existing + 14 new tests, exact deterministic two-stage output, +35/+60/+211 games, 13 prior position records retained, zero lost positions, exact five metric replay counts. Strict cache untouched.

## Daily model integration verified
Run 52589759125 success. Exact original grade and possession controls; exact research candidate changes (3,766 Skill Grade profiles, 1,534 Possession Battle profiles). Both pinned daily entrypoints worked with matched recovery provenance and historical calibration unchanged.

## Downstream integration candidate
Current milestone: run actual pinned Profiles v4.2 calculation, reconstructing the Dec 22 previous stability state with its published source pins and using the exact Dec 28 profile source 2419a33ae1259308db0bc70171a3fd7d8b584bea. Candidate local-only commit overlays recovered public shards and only newly accepted shot caches; original raw event descriptions remain intact, so profile action matching continues to fail closed for unmatched two-point counts. No provisional lineup data in legacy cache. Exact System Fit UTC-day Synergy pin d8b9c66ecb38e00b9520b53f3f2a319d6fc7f53f verified from production workflow 52558206963. Run actual System Fit and Roster Value build, readers and guards using identical other inputs and same canonical matched feeds; require strict outputs equal actual published controls. Compare candidate aggregate changes and check price/impact invariants, no private player output artifacts. Model-generated profile categories are not staff-maintained primary/secondary positions; staff positions untouched.
Hosted test pending. No live workflows changed. No merge/deploy. Exact next task: inspect downstream controls/candidate results, then implement coordinated revision-aware publication guard and incremental persistence before live activation and website verification.
