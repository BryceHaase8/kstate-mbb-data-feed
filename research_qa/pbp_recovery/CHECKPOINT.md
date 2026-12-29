# PBP Recovery V2.0 — national shadow audit (Dec 29, 2026)
Research-only branch: research/pbp-recovery-v2-20261229
Pinned production baseline: eb5e381dc7853079cc5c3084e3dfea774dd42697.
Baseline: 2,238 archived PBP games, 2,187 verified shot games, 1,778 verified lineup games. Existing production caches remain immutable. No staff data, Netlify, model coefficients, or publication workflows changed.

The read-only national replay tests exact duplicate substitution removal, restoration of missing participants from verified factual game logs, roster-confirmed zero-duration substitution pairs, uniquely supported long-miss three-point classification corrections, and same-clock event placement. Any event with multiple feasible lineup attributions is classified separately as clock-only; it is NOT accepted for On/Off. No relaxed minute threshold; original strict box, score, minute and coordinate gates remain. Replays of previously verified games quantify original-source/cache parity; production is never rewritten.

Tests pending: hosted Python compile and pinned full national replay; verify exact baseline and all 460 exclusions covered. Candidate recovery counts are research only. Downstream Possession Battle and defense models independently replay PBP; need replay-consumer parity, verified event conservation, independent manual spot checks, selection-bias and player impact analyses before release. Exact next task: review hosted summary, classify actual recoveries by reason, and validate recovered event-level data before proposing production changes.
