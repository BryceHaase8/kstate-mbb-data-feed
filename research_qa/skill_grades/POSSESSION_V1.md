# Possession Battle · model lock 1 · Dec 17, 2026

Branch `battle-grades-pilot`. The featured individual grade is Possession Battle alone. Keep the existing 20 intact. Efficiency Battle stays at team level alongside Possession Battle. This checkpoint supersedes the two-player-output experiment in BATTLES_V01.md. No production feed, layout or schedule change.

## Basketball meaning

Estimate a player's contribution to team minus opponent true shot attempts per 100 estimated possessions, conditional on role and teammates. Higher means more scoring opportunities. This measures one area of play. A player's grade alone has weak forward support and should be used with film. A 50 is neutral. A 90 is a grade on the fixed distribution scale, not a win probability or a count of possessions.

Use FGA + 0.44 FTA and pace equal to both teams' average TSA + individual turnovers − individual offensive rebounds. Team results aggregate verified games only. Report raw TSA difference, per game, per 100, both TS rates and the difference in TS percentage points. Missing games must not count as zeros. Stint reconstruction and scoring checks are documented in BATTLES_V01.md.

1. Start with individual offensive and defensive boards over expectation, expected minus actual turnovers at a comparable minute, shot and assist workload, and steals over expectation. Current rebound exposure uses player-credited live rebound outcomes on each end, converting them to equivalent minutes. Prior and uncovered minutes use the minute proxy. No tracking-based box-out claims.
2. Fit nonnegative weights to next-season team TSA margins using actual minutes of returning players in 11,471 matched games in the seasons ending in 2024 and 2025. Include a venue proxy. Defensive rebounds earned little independent weight. Steals can receive substantial weight, so review extreme steal rates. Stabilize toward league rates with 160 minutes and retain 35% of 2026 minutes capped at 150 equivalent minutes.
3. Add a peer-adjusted turnover residual for drives, pick-and-roll handling, post-ups, isolation and screening. Shrink each report using 30 opportunities and average overlapping views. Missing reports contribute no separate adjustment. The supplemental context signal shares outcomes with box turnovers and needs further monitoring.
4. Adjust with signed ten-player ridge estimates of actual net TSA, using separate program and venue effects. The selected player penalty is 40 game equivalents and program penalty 12. Remove program and venue terms from the individual score. Shrink deviations toward a neutral minute using effective minutes divided by minutes plus 100. The location is recomputed within the current sample. Freeze the scale using Dec 7 players with at least two game equivalents. Convert using the normal CDF. Players without history or exposure receive 50.

## Evidence

Historical endpoint, 5,742 games in 2026. Venue-only RMSE 10.960, four-component prior plus venue 10.706. This uses known rotations. Among players with at least 300 minutes each season and one team in each year, component-index year-to-year correlation was .614 for 796 transfers and .669 for 786 returners. This tests box production stability, not the complete grade at a new school.

Current endpoint, Dec 7 freeze to Dec 8–16. 240 later games and 2,011 players with more than half a game of later exposure. Rotation correlation compares signed projected lineup deviations with observed deviations after subtracting each game's average and accumulating for each player. RMSE is game net TSA per 100.

|Model|Rotation correlation|Game RMSE|
|---|---:|---:|
|Four components with chance adjustment|.1175|11.387|
|Lineups alone|.1100|11.298|
|Components and lineup plus team effect|.1375|10.854|
|With Synergy|.1416|10.860|
|With Synergy and final stabilization|.1469|10.911|

Final stabilization improved rotation correlation in both subwindows (.1302 to .1362 and .0770 to .0831). It cost some game accuracy and reduced the maximum among 1,383 profiles at 50 or fewer equivalent minutes from 98 to 70. This specification was chosen after seeing the comparisons. No prospective confirmation yet.

Individual test removes teammates' mean from each player's own forecast and later deviation. Continuous correlation .0533, descriptive 95% team bootstrap .010 to .098, rounded grade correlation .0619. Lineups alone .0571 continuous. Top and bottom fifths of centered effects differed by 1.27 later net TSA/100. Shared opponents, short samples and selection make these tentative. No claim that individual attribution is solved.

## Operations and checks

Dec 16 archive f671586, Synergy 9e69bc5 and roster 6a37b6f. All 5,595 exact grade IDs matched. 5,006 lineup, 397 other evidence, 192 neutral. 363 teams and 1,458 games. Full daily scratch rebuild matched the direct build byte for byte for both CSVs and the sidecar JSON. Regression checks cover future-data isolation, determinism, grade direction, missing evidence and centering.

Use a restricted scratch directory and the same Python and Node dependencies as the daily skill pipeline. From this directory run possession_history.py with ESPN past shard folder e5a1de3 and a new private fit path. Prepare the pilot cache per BATTLES_V01.md. Run possession_context.cjs with Synergy repository, roster JSON and YYYYMMDD=fullSHA arguments for Dec 7 cd146cf, Dec 10 e4d71d7, Dec 13 5d7f6e2 and Dec 16 9e69bc5. Redirect stdout to private context JSON. For possession_model.py and possession_test.py pass archived root, cache, fit and context in that order. For possession_release.py append a new output directory and --freeze once. Keep the resulting scale and fitted priors private. Only read trusted local pickle files.

Daily private rebuild with the frozen scale in the output parent:

```
OPENBLAS_NUM_THREADS=1 python possession_daily.py ESPN_REPO SYNERGY_REPO ESPN_REF SYNERGY_REF ROSTER_REF PRIVATE_FIT NEW_PRIVATE_OUTPUT
```

The calculation emits a separate possession.json, players.csv, teams.csv and sources.json. Publication remains disconnected. Next task is to evaluate this lock on later untouched weeks, especially sparse minutes, high-steal players, transfer roles and team-centered player results.

## Dec 18 release review · battle-grades-pilot from f09a152

Retain V1. Among 2,813 players with 200+ minutes, 13 of the top 20 had over 1.5 estimated net attempts from takeaways before lineup adjustments (12 of 20 among 103 Big 12 regulars). Capping that term and refitting moved 48 grades by at least ten across the roster. Within-team future player correlation changed .035 to .043 (174 games), .021 to .029 (66), .2183 to .2184 (nine new games, 89 players). These small exploratory differences do not establish a threshold. Use for screening, especially cautiously for steal-driven extremes. Dec 7 through 17 test r=.049 for continuous player values and .057 for integer grades. Coverage, determinism, time isolation and neutral fallback passed.

Daily --bootstrap regenerates the Dec 7 scale from pinned sources. Reproduced the original scale, 5,595 Dec 17 scores, 5,007 with lineup evidence and 192 neutral defaults. Publisher rejected a Dec 17/16 date mismatch and accepted matched Dec 16. PR 39 merged as 35bc795 using model 8440d59. Corrected duplicate workflow condition and stale checkout pin. Artifact download blocked, verified by SHA256 instead. Hosted test 50318279571 and main dispatch 50318627627 passed. Public skill-grades-feed/possession.json at 8323a14 matched local Dec 16 byte for byte. Original grades.json unchanged. Refresh follows successful Refresh DI skill grades runs on main. First automatic trigger not yet observed. Next task is website integration using possessionBattle[athleteId + ":" + teamId] only when season and through match grades.json, preserving zero and hiding missing scores.
