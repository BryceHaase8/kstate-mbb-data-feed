# Stock Watch V5.5 staging • December 19, 2026

Research branch stock-valuation-pilot from 2948f79. Private dry run only. No public feeds, staff fields or schedules changed.

V5.4's proportional adjustment reversed 130, 101, 100 and 103 recommendations relative to current live estimates in four replays. V5.5 retains the provisional hold, preserves unchanged active observations with the same team, group, live value and appearance IDs, and trims only the larger side of new adjustments in proportion to adjustment dollars. Whole-dollar ties resolve by ESPN ID. No fresh adjustment crosses the live price. Previously carried prices stay fixed. Infeasible pools stop staging, leaving the last release intact. This can dampen legitimate role increases. Fixed aggregate dollars are a modeling choice, not transaction validation.

| Subsequent Game Score rank | Live | V5.4 | V5.5 |
|---|---:|---:|---:|
| Dec 8–12, 4539 | .40000 | .41545 | .41275 |
| Dec 14–18, 3697 | .40872 | .42404 | .42129 |

Reused windows. Conditional team bootstrap 95% intervals for V5.5 gain vs live were [.0102,.0153] and [.0096,.0154]. Both candidates remain frozen for future evaluation. No verified Dec 20–24 outcomes on main c4e5b3b. No specific prior-DII validation.

## Replay

Use single-thread BLAS and OpenMP, private scratch and the [V5.3](NIL_V53.md) argument order with a new private output directory prepended. Final snapshot must also contain the original public/stock_watch manifest and current month. The four ordered input snapshots are c18863e, 18f2a5a, 34113f7 and ab341b1. Update only the outcome directory to score fresh evidence. Run python -m unittest test_nil_stage from this directory. From a trusted local portal checkout with matching history files run node PATH/check_nil_site.cjs STAGE_DIR ORIGINAL_NIL_JSON.

Four unit tests passed including infeasible quiet day, repeated snapshot, ordering and invalid prices. Two staging builds (one using cached panels) matched byte for byte. Dec 19 model 4,393,575 bytes, 12,745 rows, 2,573 changes. Local Node test used archived site handlers and extracted app loader with mocked fetch, DOM and frozen freshman baseline lookup. Changed prices matched. Transition suppressed day, week and month comparisons, season returned 6,108 rows and a sampled profile matched. No deployed browser test.

This is a single transition rehearsal. Live operation still needs separate upstream model and historical candidate state, one-time transition metadata, a UI explanation of calibration alongside the upstream weighting, and coordinated publication of history and player estimates with rollback. Never replace an already published historical day with these test files.

Next task — compare frozen V5.4 and V5.5 against live on verified Dec 20–24 games before selecting the production version.
