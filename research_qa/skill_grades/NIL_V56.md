# V5.6 universal coverage and caps • December 20, 2026

Research branch stock-valuation-pilot from 11d3027. No changes to main, the scheduled V5.5 activation or independent comparison.

Run nil_v56.py with historical logs and stock directory from NIL_PILOT.md, outcome logs from ab341b1, then snapshots c18863e, 18f2a5a, 84e6b52, 045dad9, 34113f7, ab341b1 and 8ea0a77 in order using nil.json and public/portal_game_logs_2027. Limit OpenMP and BLAS to one thread. Cached private frames were used for the policy sweep. All active IDs received a prediction on all seven dates. The V5.5 first-release calculation matched the Dec 20 preview exactly. The first exploratory sweep inadvertently retained the old provisional lock. Removing that lock for experimental policies allowed testing the intended effects. Results below use the corrected sweep.

Five fixed ID folds fit the V4 benchmark. Balance log differences within source and playing-time bands using minute shrinkage. Apply accelerated rules for qualifying school-prior freshmen and role jumps. Quarter the provisional adjustment except under full. Preserve protected sources, inactive prices and same-evidence carry. Trim excess one-sided adjustments proportionally for zero net change without reversing directions. Candidate caps are on the overlay relative to upstream. They are not day-to-day change limits.

| Policy | Dec 8–12 production rank | Dec 14–18 | Max Dec 20 overlay | Daily changes over $100k |
|---|---:|---:|---:|---:|
| V5.5 | .41275 | .42129 | $662,784 | 198 |
| Universal 10% or $100k maximum | .40587 | .41414 | $100,000 | 204 |
| 10% only | .40735 | .41584 | $709,632 | 208 |
| Flexible | .40909 | .41696 | $250,000 | 208 |
| Flexible with full provisional weight | .40924 | .41712 | $250,000 | 208 |
| Hybrid | .41441 | .42161 | $312,536 | 207 |
| Wide 100% ceiling | .41567 | .42351 | $1,454,379 | 218 |

Flexible uses 10% plus ten percentage points times minutes/(minutes+200), capped at $250k. Hybrid uses this except for qualified accelerated players (75% or $500k maximum). 829 hybrid proposals hit a limit before final balancing. Of 4,729 active players, 4,445 changed from upstream, 146 were protected and 138 retained the same rounded price after scoring. Kansas State total was $8,362,617, 12 changes. Team totals may move even when the national total stays flat.

Two reused windows with 4,539 and 3,697 players. Hybrid vs V5.5 paired school intervals on fixed Game Score ranks were [.0007,.0026] and [−.0006,.0012]. Legacy ranks improved .41085→.41722 and .37880→.38663. Jump ranks fell .22180→.21611 and .26443→.26015. Minutes ranks overall improved .48202→.48471 and .47685→.47814. Multiple exploratory comparisons and out-of-population V4 extrapolation limit inference. No verified NIL deal labels.

Four transitions Dec 16–20 included 21,139 player comparisons. Hybrid absolute movement p99 was $97,180 vs $96,270 V5.5. The $1,110,368 maximum arose upstream with identical hybrid adjustments on both dates. Protected-price, unchanged-evidence and total-dollar checks passed. No new independent outcomes or production integration.

Next task — test preserving the V5.5 role-jump treatment within universal evaluation on fresh evidence before proposing any change to the approved release.
