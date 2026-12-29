# PBP Recovery V2.0 — national shadow audit (Dec 29, 2026)
Research-only branch: research/pbp-recovery-v2-20261229
Pinned production baseline: eb5e381dc7853079cc5c3084e3dfea774dd42697. Existing production caches immutable; no staff data, models, publication workflows or Netlify changes.

## Phase 1 completed
Hosted run 52567044838 passed all 2,238 games and 460 excluded lineup cases. Baseline 2,187 shots / 1,778 lineups. Candidate +35 shots, +60 complete lineups, +151 additional clock-only games with ambiguous event attribution. Of 35 minute failures, 33 involved one athlete. Strict controls: shots 2,176/2,187 exact; lineups 1,740/1,778 exact. No release approved.

## Phase 2
New read-only national workflow separates exact interval minutes from ambiguous event types; runs the real pinned Possession Battle and defensive/rebounding replay consumers on all existing and candidate games; rejects a metric if its required event type has uncertain attribution. Measures individual box reconciliation for rebounds, minor minutes tolerance sensitivity (not acceptance), missing-ID evidence, a bounded 30-game read-only ESPN official-summary probe, control differences, and national/K-State coverage and descriptive eFG on/off margin changes. The live-summary probe is separate from pinned national counts. Existing estimated role sorting is unchanged; do not interpret these results as tracking or staff-position overrides.
Tests pending: Python compilation and hosted shadow execution, result artifacts, exact baseline. Candidate counts and effect sizes are not production-approved. Exact next task: inspect the phase-2 results and manually validate affected cases, then run a frozen-parameter downstream grade/position/possession model scoring comparison before any production change.
