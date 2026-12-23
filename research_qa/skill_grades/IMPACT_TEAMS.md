# Team translation of Impact V4
Dec 23 2026 • impact-v4-audit from e5597f4 • offline only

Use [RAPM replay fixtures](IMPACT_RAPM.md) and the October 2026 research_team_context.json. Run OPENBLAS_NUM_THREADS=1 python impact_teams.py PRIVATE_FIXTURES PAST_LOGS TEAM_CONTEXT. All 19 impact unit tests passed. The Dec 22 frozen forecasts are untouched.

## Design
Replay the Dec 7 box and Dec 8 Synergy inputs to estimate the previous rotation scale on Dec 9–13. A separate slope uses 183 two-sided team games in that interval. Freeze both before Dec 14–22. Use Dec 13 snapshots to predict 374 paired box games across 358 teams including games without verified substitution logs. These dates overlap prior development. This is not the independent 400-game test.

Sum five player slots by prior minutes share. Predict efficiency from the earlier league mean plus own offense minus opposing defense with a fixed ±1.5 home/away adjustment per side. Listed venue can misclassify neutral sites. Use average estimated possessions across sides. The team benchmark uses earlier opponent-adjusted box efficiencies with five games of shrinkage. V3 splits total equally. The exploratory blend averages calibrated V4 and team predictions equally.

## Errors per 100 possessions
Lower root mean squared error is better. Margin uses individual games. Offense and defense use each team's mean prediction error over the evaluation period, then weight teams equally. The last column uses the 29 games between two high-major teams.

| Estimate | Margin | Offense | Defense | Both high-major |
|---|---:|---:|---:|---:|
| Venue only | 29.08 | 14.90 | 14.28 | 21.80 |
| V3 | 23.05 | 12.46 | 11.93 | 21.17 |
| Context before scaling | 22.15 | 11.96 | 11.55 | 21.08 |
| Calibrated context | 20.60 | 11.33 | 11.05 | 21.34 |
| Team benchmark | 19.78 | 11.12 | 10.78 | 18.68 |
| Equal blend | 19.76 | 11.01 | 10.63 | 19.68 |

Across 141 games involving at least one prior-season ACC, Big Ten, Big 12, Big East or SEC team, V4 margin error was 21.69 against those opponents versus V3 at 26.48. Both sides qualify in the 29 head-to-head games. Conference membership uses prior-season names. In the smaller head-to-head sample V4 did slightly worse than V3.

Paired game bootstrap intervals (3,000 draws) for margin RMSE differences were −3.23 to −1.68 for V4 minus V3 and −0.44 to +0.42 for blend minus team. Repeated teams limit inference. Actual game minutes worsened V4 margin RMSE to 21.52. Rotation choices can respond to game score.

## Upper tail
18 teams with a top 1% player among those with 200+ prior minutes faced teams without one in 37 games. Mean predicted minus observed margin was +0.48 for calibrated context and +9.74 for the steeper team-fitted scale. Trimming all scores at that percentile raised subgroup error from 19.30 to 19.56. Keep the existing scale provisional. Team results cannot isolate an individual's contribution.

**Next task** — Test whether pregame changes in player availability improve forecasts beyond team history alone on a separate set of games.
