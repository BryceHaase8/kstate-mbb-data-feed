# 11 Ball Security v0.1
2026-12-13 • research-skill-grades-20261212 • 5634ac1. Development candidate only. No publication or scheduling changes.

Run node security_test.cjs ../.. ../../../syn and node security_v01.cjs ../.. ../../../syn with ESPN f83b696 and Synergy snapshots through Dec 7 and 10. Use security_data.load and separate security_v01.fit and score privately.

Grade fewer turnovers than expected per 40. Estimate expected turnovers from minutes, assists, FGA and FTA by weighted regression on Nov 12 data. Use separate 2026 regression for historical priors. Select historical and current shrinkage on Nov 13–21. Grade knots from Nov 21 profiles with ≥50 minutes. Hold athlete shards 96–127 out. Display TOV/(FGA + .44 FTA + TOV) as an approximate involvement diagnostic only.

Fit Dec 7 residual workload using joint ridge on drive, handler, isolation, post and screener volumes per 40 stabilized with 100 minutes. Missing terms supply no correction. Keep distinct action turnover rates and opportunities. Overlapping actions never increase turnover counts. The nonnegative incremental slope for action turnover rates fitted to Dec 8–10 residuals was zero. Retain the box-only comparison.

Through Dec 10, 40,439 of 45,297 player turnovers reconciled to exact player/team/game counts. 32,946 explicitly labeled bad passes. Zero explicit lost-ball descriptions despite generic Lost Ball Turnover event types. Do not infer dribble safety, treat unclassified as unknown or use type counts as extra turnovers. No reliable pass-attempt denominator.

5,587 scored, 4,883 with minutes and action context, 3,950 grades changed. 3,143 at ≥100 minutes, 2,061 limited, 159 history only, 224 neutral 55. Min/p10/p25/p50/p75/p90/max 0/31/44/55/65/80/100. 245 at 90+, ten below 100 minutes. Among 100+ minutes and 20+ respective opportunities, median drive 54, handler 55, post 49, isolation 57, screener 53. Groups overlap.

Held-player minutes-weighted RMSE in turnovers per 40. Nov 21 to Dec 7 adjusted residual forecast 1.270 versus neutral 1.319 and raw residual 2.007 (1,164). Same-period Dec 7 workload error 1.002 → .962 with action mix (1,326). Dec 7 inputs to Dec 11 outcomes, scoring against box-adjusted residuals, 2.139 → 2.143 (84). Limited reused diagnostic. No demonstrated forward gain from action mix. Synthetic, full replay, fold isolation, no-context fallback, Decision Making v0.3 and extraction tests passed.

Next task — review role differences, sparse outliers and sensitivity to action workload before provisional lock.
