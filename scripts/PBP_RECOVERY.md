# PBP Recovery V2.0 — production integration candidate
Dec 29, 2026. Branch integration/pbp-recovery-v2-20261229; base eb5e381dc7853079cc5c3084e3dfea774dd42697; research checkpoint research/pbp-recovery-v2-20261229 at 7b04ec7e4351e3241cc3171384ea910d01103f74, path research_qa/pbp_recovery/CHECKPOINT.md.

Phases 1–5 complete. Phase 5 run 52581982886 reproduced 111,900/111,900 published grade values, 5,595/5,595 Possession Battle scores, all 3 public aggregates, restored 13 held position profiles, 7/7 tests. +35 shots, +60 complete lineups, +211 position games. Metric replay additions +176 rim, +170 disruption, +156 offensive rebounds, +153 defensive rebounds, +81 possession. 3,766 grade profiles changed in shadow. Existing tolerance and model calibration unchanged.

## Publisher integration verified
Run 52586288741 success: 7 existing + 14 new tests, exact deterministic two-stage output, +35/+60/+211 games, 13 prior position records retained, zero lost positions, exact five metric replay counts. Strict cache untouched.

## Daily model integration candidate
Current milestone: run actual pinned daily_publish.py and possession_daily.py in isolated shadow copies, with narrow checked overlays to consume matched staged public shards and metric-specific replay evidence. Preserve historical fit and reference scale, existing grade formulas, opportunity adjustments and original strict control. Check each recovered input against raw/box/strict-cache hashes and exact matched canonical roster and cutoff. Same-date override restricted to local candidate copies; production date-only guards remain untouched. The hosted test compares both strict outputs to published values, and candidate counts and grade changes to Phase 5. Tests pending. No live workflows changed, no merge/deploy. 
Exact next task: inspect daily-entrypoint integration results; after green, implement matched Profiles/System Fit and coordinated versioned release guards. Daily publication, persistent recovery retention on future source corrections, and live website validation remain outstanding. No live summary or relaxed minutes candidates accepted.
