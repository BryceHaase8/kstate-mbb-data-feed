# Current Impact historical sensitivity • Dec 24 2026
Branch impact-v4-audit from 6cd598e. Offline diagnosis only. No player overrides, feed change or production change.

A prior that missed rankings qualification can retain full historical score after 400 prior minutes. V3 also uses past box rates to smooth current statistics. Resetting both paths is therefore a sensitivity test. Recompute the starting score with only current ESPN evidence, carry the change equally into both scaled components, then reapply peer stabilization. Hold learned effects fixed. The current replay uses the rounded shadow components and may differ by a hundredth. Compare [RC1](IMPACT_CURRENT.md) using the same development windows.

| Historical reset | First | Second | Pooled error reduction % |
|---|---:|---:|---:|
| None | .26990 | .25953 | .26316 |
| Every unqualified prior | .20929 | .23345 | .22500 |
| Full through 10 MPG, taper to zero at 18 MPG | .25092 | .23658 | .24160 |
| Same taper only for positive unqualified priors lifting the score | .26879 | .24895 | .25589 |

395 games. Paired game bootstrap 95% interval for the tapered change −.03762 to −.00599 percentage points, positive-only −.01862 to +.00330. Thresholds exploratory. Among 994 players in the taper group, 24 reached +3 under the reference and 10 in the positive-only replay. These counts do not identify individual errors. Retain the reference pending further testing.

Run node impact_history.cjs SITE FIXTURES DAY for 07 and 13 from the prior replay and 00 from the private Dec 23 stage. Run python impact_history.py FIXTURES STAGE PAST_LOGS. Used cached team snapshots for this comparison. Archived JS values matched before perturbation. No independent retest.

**Next task** — Isolate historical score weighting from historical box-rate smoothing and test them separately on additional games.
