# Stock Watch V5.2 research replay • December 19, 2026

Branch stock-valuation-pilot from 9b5128e. Public prices and scheduling unchanged. Run nil_replay.py with one BLAS and OpenMP thread, [pilot](NIL_PILOT.md) historical directory, stock directory, latest game-log directory and snapshot roots in order. Each root holds public/portal_game_logs_2027 and nil.json copied from that commit's public/nil_estimation_model_2027.json. Use c18863e, 18f2a5a, 34113f7 and ab341b1. Outcomes through Dec 18 from ab341b1. Subsequent replays change only the outcome directory for these snapshots.

Five calendar days following issue date, Game Score and minutes per team game including missed games. Price ranks compared with subsequent outcomes via Spearman correlation. Both windows previously used for research, different live versions, overlapping athletes. This replay uses all unique V4 matches, removing the separate archetype roster requirement. That adds two scored players on Dec 13 vs [V5.1](NIL_V51.md). No reliable market-dollar outcome labels.

V5.1 uses the balanced prior specification. Freeze resets only active under-10 players to preseason. It adds $13.62M across the Dec 19 pool, hurts overall ranking in both windows and gives inconsistent under-10 results. Reject a blanket freeze.

V5.2 uses five stable ESPN ID remainder groups for prediction, excluding each group's V4 labels from training. This avoids regrouping when the active pool changes. The model keeps V5.1 shrinkage and centers adjustments in each minute band. Apply a second centering step with exploratory limits of 10% and $100,000 per player relative to current Stock Watch, whichever is smaller. Round to whole dollars with largest remainders. These limits apply to the overlay, not daily changes in underlying prices. Held prices remain fixed. Twelve synthetic order, activity and size checks passed.

| Games | n | Live | V5.1 | Freeze | V5.2 | Live minutes | V5.2 minutes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dec 8–12 | 2166 | .4033 | .4182 | .4143 | .4111 | .4371 | .4446 |
| Dec 14–18 | 1713 | .3976 | .4114 | .4084 | .4050 | .4169 | .4255 |

Conditional team bootstrap 95% intervals for V5.2 production rank gain were [.0059,.0097] and [.0051,.0097]. Under 10 MPG, freeze vs V5.1 was .1771 vs .1928 and .1119 vs .1024. All four snapshots passed dollar conservation and held-price checks. On Dec 19, 2,339 of 2,484 matches were active. Median absolute V5.2 overlay was $9,558 and maximum $100,000 vs $1,047,100 uncapped.

Of 1,987 active matches with identical cumulative minutes and live prices from Dec 18 to 19, absolute V5.2 change was $9 median, $2,551 at p95 and $120,685 maximum. Team context and game counts can change even with identical minutes. Release remains blocked by this tail risk and missing fresh outcomes.

Next task — replay the fixed Dec 19 candidate against Dec 20–24 games with a no-new-appearance carry-forward comparison and audit its effect on total dollars before release.
