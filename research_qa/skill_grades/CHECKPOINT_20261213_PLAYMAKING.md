# 08 Playmaking v0.1
2026-12-13 • research-skill-grades-20261212 • a9ab813. Research candidate. No site or scheduling changes.

Run node playmaking_test.cjs ../.. ../../../syn and node playmaking_v01.cjs ../.. ../../../syn here with pinned repositories. Both CLIs print aggregates. Keep fitted objects and players private. Separate load, fit and score. ESPN f83b696 and four pins from shot_context_data. Grade inputs through Dec 10 assuming one-day report lag.

Forecast assists per 40 in the current role. Shrink 2026 history toward DI mean and 2027 toward history or newcomer prior. Select minute strengths on Nov 12 forecasts for Nov 13–21, using athlete shards 0–95. Fixed reference knots from Nov 21 forecasts with 50+ minutes. Population-only profiles use grade 55. Percentiles separate.

Use rim and three shares only for passer games where attributed made shots match recorded assists. Drive, post and handler reports supply eight pass-to-shot intensities including screener and other recipients. Multiply rounded frequencies by report opportunities per 40 as proxies. Center and scale observed routes separately, clip at three SD, attenuate by minutes (50) or linked assists (10). Average available route signals to avoid summing overlapping reports. Fit one nonnegative passing slope and two destination slopes to baseline errors with minutes-weighted ridge on Dec 9 and 10 outcomes from snapshots through Dec 7 and 8. Penalty equals training minutes. Independent route slopes produced unstable negative signs. Shared slope favors interpretability. Missing signals add no correction. Teammate conversion, role and pace remain confounders. No complete potential assists, passing accuracy or direct shot quality.

5,587 graded. 3,143 current with 100+ minutes, 2,061 limited, 159 historical only, 224 population only. Synergy 4,707 (4,243 drive, 3,674 handler, 2,909 post). Linked assists 4,073. Combined context changed 892 grades. Min/p10/p25/p50/p75/p90/max 6/27/42/56/65/80/100. 226 at 90+, 23 below 100 current minutes.

Dec 11 diagnostic on 84 held athletes, inputs through Dec 9, fitted offsets include Dec 10 outcomes. Minutes-weighted RMSE 2.617303 baseline, 2.617691 destinations alone, 2.617031 full. Negligible difference. Reused during design. No independent accuracy claim. Synthetic, national, replay and holdout isolation checks passed plus 25 Shot Making and six Synergy assertions. Film and full validation deferred.

Next task — review primary guards, secondary creators, passing bigs and high sparse grades before provisional lock.
