# 12 Off-Ball Offense v0.1
2026-12-13 • research-skill-grades-20261212 • b7c0677. Research candidate. No site or scheduler change.

Run node off_ball_test.cjs ../.. ../../../syn and node off_ball_v01.cjs ../.. ../../../syn. Use private load, fit and score separately. ESPN f83b696 and shot_context_data Synergy pins. Latest input cutoff Dec 10. Keep players and model private.

Estimate assisted field points received per 40. Match athlete, team and game with exact attempts and makes (36,230 of 42,323 positive-minute log entries across the pinned feed). Require a distinct teammate with a game log for credited assisted points. Use only reconciled minutes in that rate. Earlier assisted scoring through Nov 21 predicts Nov 22–Dec 7 to choose stabilization. Current role, teammates and pace can affect this proxy. It misses productive movement without a shot, spacing, fouls and screening for others. Some handoffs, assisted baskets and spot-ups involve on-ball creation.

Synergy features are cut, off-screen, handoff and spot-up possessions per 40 with 50-minute stabilization, multiplied by PPP regressed to each play mean with 15 opportunities. Check shot subsets against box makes and misses. Missing feature means no recorded contribution, with baseline fallback when none usable. Fit positive ridge slopes jointly against concurrent matched scoring among players with ≥50 matched minutes covering ≥75% of minutes. Joint regression does not pool event counts. Estimate convex blend on Dec 7 reports versus Dec 9–10 outcomes, refit role slopes and anchor grades on Dec 9 (100+ matched minutes for knots). Exclude shards 96–127. Synergy-only uses the context estimate. Movement PPS is available for inspection separately. Adding it as another predictor eliminated cut and handoff slopes. Avoid treating it as independent.

Dec 11 check on 74 held players using Dec 9 inputs with blend tuned through Dec 10. Minutes-weighted RMSE 5.821 assisted only, 5.821 context only, 5.789 combined, 5.815 combined with movement. Exploratory comparison reused for model choice. No independent validation yet.

5,587 grades. 4,765 both sources, 330 assisted only, 89 context only, 403 neutral 55. 3,983 changed from the baseline including fallback transitions. Min/p10/p25/p50/p75/p90/max 0/32/44/54/62/78/100. 190 at 90+, 17 limited. Among 100+ minutes, ≥75% matched and ≥10 role opportunities, upper quartile by opportunities per 40, overlapping groups. Cut 192 median 64, off-screen 88 median 85, handoff 81 median 67, spot-up 546 median 71 and movement 594 median 76. National replay, training isolation, missing-data checks, synthetic and both extraction suites passed.

Next task — review cutter versus shooter balance and overlap with shooting and finishing before provisional lock.
