# 09 Shot Selection v0.1
2026-12-13 • research-skill-grades-20261212 • a7c393c. Research candidate. No site or scheduler change.

Run node --max-old-space-size=4096 shot_selection_test.cjs ../.. ../../../syn and node shot_selection_v01.cjs ../.. ../../../syn. Use private load, fit, score separately. Same pinned inputs as Shot Making (ESPN f83b696, Synergy e4d71d7). Keep maps and player outputs private.

Estimate expected field points per chosen attempt. Exclude opening day Nov 2 from scoring to initialize peer history. Use prior-date national zone, distance and linked shot type with athlete fold excluded and peer estimates frozen after Nov 21. Update individual conversion residuals by family (rim, short paint, midrange, all threes) only after the full day. Include pre-2027 three-point history regressed toward training mean with 100 attempts. Select residual strength and history slope on Nov 13–21 outside held shards 96–127.

Compare national shot value with early peer averages in workload bands below 8, 8 to under 14 and at least 14 FGA per 40, pooled below 50 minutes. Add the player's prior ability adjustment on chosen shots less the adjustment implied by the peer family mix. Regress margin toward zero with 30 neutral attempts. Grade via fixed early knots from training players with 30+ eligible attempts. Generic comparator omits ability adjustment. Percentiles among observed players only. This measures shot diet under observed circumstances. No verified clock, alternative opportunities, foul value, role assignment or causal decision quality. Four Synergy contest reports supply compatible marginal shares for 3,444 players through Dec 10. Only 25 complete candidate partitions. Do not infer event labels or apply contest penalties.

5,587 grades from 182,366 attempts. 897 neutral 55, 2,263 with 1–29 attempts. 2,920 changed versus generic. Min/p10/p25/p50/p75/p90/max 0/36/51/56/68/84/100. Flagged 105 of 348 grades ≥90 under 30 attempts.

Held athletes after Nov 21 through Dec 11, 23,463 shots. Make Brier 0.227043 national vs 0.226649 personal. Later national shot-mix RMSE in expected points per attempt with frozen early workload, weighted by later attempts, 996 players. Peer only 0.09149, raw early 0.08736, stabilized 0.07542. Among 686 sparse players 0.10693/0.11048/0.09266. These diagnostics do not validate decision quality. National replay, same-day outcome reversal, held/late outcome perturbation, ordering, synthetic checks and 51 Shot Making assertions passed.

Next task — review high grades on small samples, rim specialists and high-workload perimeter creators before provisional lock.
