# Impact portability • Dec 23 2026
Offline on impact-v4-audit from 5243a20. Production and the five frozen forecasts remain unchanged.

## Availability
Use the [team replay](IMPACT_TEAMS.md) with a fixed earlier team benchmark, rolling minutes from positive game logs and prior-season qualified V3 for Nov 23–Dec 7, then calibrated Dec 13 V4 for Dec 14–22. Both are development checks. Earlier ratings missing from the qualified pool contribute zero. Each game requires earlier opponent-adjusted ratings and at least four or six prior valid boxes respectively. Team histories use all earlier boxes including unmatched opponents, so baseline errors can differ from the earlier two-sided-only replay. Matchup adjustments subtract the opponent's rotation change.

| Window | Games | Baseline margin RMSE | Last three vs season | Prior nonappearance | Actual minutes diagnostic |
|---|---:|---:|---:|---:|---:|
| Earlier | 671 | 19.224 | 19.190 | 19.186 | 19.434 |
| Later | 374 | 19.744 | 19.782 | 19.717 | 20.751 |

Remove regulars averaging 18+ minutes per team game who missed the previous box and redistribute minutes proportionally. Only 88/187 and 111/182 flagged player-games remained absent. Paired 3,000 game bootstrap intervals for RMSE changes were −.094 to +.011 and −.169 to +.132 points per 100. Repeated teams limit inference. No confirmed injury feed. Actual minutes respond to game state.

Inspired by [aWOWY](https://hey-metrics.com/docs/awowy), compare each team's opponent/venue-adjusted margin residual when any regular rated two points above its rotation average missed the game versus all such regulars present. Require zero logged minutes to flag a miss. Mean differences were −0.27 over 17 paired teams and +6.91 over 28. Changing eligibility, selection and other absences preclude causal interpretation.

## Transfer translation
[Basket Under Review](https://www.basketunderreview.com/transfer-portal-notebook-vol-2-how-context-matters-in-player-evaluation/) motivated a separate move-up check. Use qualified 2025–26 V3 ratings only. Current V4 already observes destination performance. Require current positive minutes, matching IDs, both programs in historical context and complete predictors. Excludes players who never appeared. H denotes prior ACC, Big East, Big Ten, Big 12 or SEC membership. L denotes remaining matched programs. Changes are per appearance through Dec 22 versus last season.

| Move | Players | Minutes change | Points change |
|---|---:|---:|---:|
| L to H | 203 | −10.15 | −6.10 |
| H to H | 131 | −2.54 | −0.26 |
| L to L | 455 | −4.48 | −1.62 |
| H to L | 40 | −1.08 | +2.34 |

Five folds hold entire destination programs out. Standardized ridge predicts minutes and points per destination team game including missed games. Across 829 transfers, prior MPG and PPG yielded RMSE 8.736 and 4.579. Adding both schools' prior strength yielded 8.242 and 4.315. Adding V3 yielded 8.246 and 4.302. Move-up errors were 9.483/4.838, 8.474/4.370 and 8.467/4.314 respectively. Same-year cross-validation is exploratory.

Prior V3 correlation with new within-game offensive plus defensive lineup outcomes was .119 across 709 transfers and .049 across 170 moving up, requiring centered exposure of 50 on both sides. This noisy teammate-relative measure includes rotation effects. Do not assign a uniform tier penalty.

## Replay
Run OPENBLAS_NUM_THREADS=1 python impact_portability.py PRIVATE_FIXTURES PAST_LOGS TEAM_CONTEXT using the team replay fixtures. Full and cached availability and transfer tests agreed. Lineup diagnostic ran with cached inputs. All 22 Impact tests passed. Independent validation is pending.

**Next task** — Validate destination role and team-strength predictors across earlier transfer classes with an entire season held out.
