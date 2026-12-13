# 13 Screening & Rolling v0.1
2026-12-13 • research-skill-grades-20261212 • 943c71a

Development lock only. Report as Roll & Pop Effectiveness with an all-screen outcome proxy. Synergy credits points per chance (PPC) on all picks, including actions without a screener touch. This measures outcomes involving teammates, scheme and opponents. Screen contact, separation, angle and short rolls are unobserved.

Use the four shot_context_data pins through Dec 10 and ESPN f83b696 roster. Match unique athlete and team. All Screens supplies 86,004 picks, with 46,104 reported rolls and 15,843 pops in the matched pool. Never add marginal reports to exposure. Retain roll, pop, touch, rim, three, pass, turnover and terminal P&R evidence for inspection. Roll pass PPC is only a proxy.

Fit on athlete shards 0–95. Recover integer points from rounded PPC when unique below 1,000 picks. Choose prior exposure by minimizing pick-weighted error predicting Dec 7 to 9 cumulative increments from Dec 7, excluding unusable deltas. Shrink toward pooled training PPC. Freeze Dec 9 reference using 30+ picks. Approximate underlying spread by dividing shrunk deviations by the square root of the observed weight, then center reference median on the population prior at 55. This calibration is provisional. Score later snapshots with the same model. Percentiles rank observed estimates separately.

## Checks completed
- Dec 7 to 10 held shards 96–127, 380 players and 1,651 incremental picks. PPC RMSE raw .61961, Dec 7 pooled .55367, adjusted .55333. Shrinkage selection used training players through Dec 9, so this is a retrospective check.
- Dec 9 to 10 forward subset, 88 players and 289 picks. Raw .67565, pooled .60774, adjusted .60691. Both team bootstrap 95% intervals for adjusted minus pooled include zero (2,000 draws). Snapshots can include corrections. No reliable edge over the population mean yet.
- Tested nine additional signals individually on development residuals. Three-point PPC improved both point estimates but the fitted association was negative and both team bootstrap intervals crossed zero. Roll pass PPC gains were negligible. Retain the simple estimator. No independent replication or film validation.
- All 5,587 graded. 975 with 30+ picks (p10/median/p90 47/55/63), 3,256 limited, 1,356 without usable reports at 55 with null percentile. Overall 33–78. One to five picks 52–61. Adding a made two versus a miss moved grades by at most two.
- Among 30+ picks, majority roll 689 median 55, majority pop 33 median 54. Small pop sample. Pearson correlations with Off-Ball .260 (766 nonlimited comparisons), Finishing .200 (970), Threat .043 (701), Rim Pressure .106 (975), requiring positive comparison exposure for the latter three.
- National replay, fold and cutoff isolation, serialization, sparse and malformed input, ties, monotonicity and extractor checks passed. Run node screening_test.cjs ../.. ../../../syn, node screening_review.cjs ../.. ../../../syn and node synergy_extract.cjs --self-test. Keep model and player outputs private. No deployment or scheduler change. Revisit predictive strength during the joint 20-grade review.

Next task — develop 14 Post Scoring.
