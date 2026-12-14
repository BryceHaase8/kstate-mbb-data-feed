# Defensive transfer adjustment · staging only

Tested against roster-transfer-v8 210c9ed. This package uses the original Portal_V8_ARCHETYPES_TRAITS_TEST.zip and includes the prior updates. No production change.

## Decision

Adjust the program component in team defense only. For a player moving schools, split the difference between the existing context and an experimental alternative derived from team-level results. With source and destination offense measured above the DI average and defense as points prevented, divide each by five. The old context weights source offense, source defense, destination offense and destination defense at 10%, 20%, 15%, 35%. The alternative uses 30%, 35%, 30%, 0%. These are predictive associations, including program quality, not evidence that scoring directly improves defense.

The halfway adjustment enters team AdjD and the 10,000 simulations in proportion to assigned minutes. Team-only treatment avoids changing individual evaluations, minutes, incumbent ratings or grades. In 1,358 previous transfers, applying the full context change to player estimates worsened defensive proxy error from 0.724 to 0.818. The daily ESPN inputs are unchanged. Neither a new tracking feed nor historical ratings are needed at runtime.

## Team replay

Mean absolute errors in points per 100 possessions. Lower is better. Old and staging models share the same rotation. High turnover means at least 100 of the 200 projected minutes went to incoming DI players.

| Sample | Teams or team-seasons | Old AdjD | Staged AdjD | Old opponent scoring | Staged opponent scoring |
|---|---:|---:|---:|---:|---:|
| Five completed seasons | 1,485 | 3.210 | 3.166 | 3.605 | 3.571 |
| High turnover, completed | 415 | 3.175 | 3.121 | 3.550 | 3.496 |
| 2025–26 | 269 | 3.493 | 3.442 | 3.776 | 3.742 |
| 2026–27 through Dec 13 | 268 | 3.353 | 3.325 | 4.963 | 4.916 |

The biggest risk is overinterpreting small changes. Approximate paired 95% bootstrap intervals for AdjD error improvement include zero in 2025–26 (−0.005 to +0.107) and early 2026–27 (−0.035 to +0.090). High-turnover 2021–22 AdjD error rose from 3.119 to 3.139. In 2025–26 overall efficiency margin error rose from 4.779 to 4.786. Treat small differences as inconclusive.

The more aggressive model that separated steals, blocks, defensive rebounds and fouls improved 2025–26 AdjD error to 3.371 but worsened early 2026–27 to 3.471. Team data alone cannot resolve individual containment, coverage, switching or shot deterrence. Historical Synergy and grade snapshots were not available across this replay.

## Test design and replication

Use the [team replay](TEAM_VALIDATION.md) setup with the original 210c9ed patched app.js. In the scratch directory add rosterlive and public/portal_game_logs_2027 from the Dec 13 fixture. Run node PATH/defense.cjs PATH/TO/ORIGINAL/app.js and python PATH/defense.py (pandas, NumPy, scikit-learn). Keep defense.json private. validate.cjs checks automatic updates, interrupted refreshes, recovery and rollback. Browser testing covered adding a transfer, stable player estimates, aggregate arithmetic, auto-fill, zeroing and the installer (440 files).

The program mapping uses prior-season ESPN stats. Identities were known by Dec 13. Exclude teams without enough prior DI players to fill a position-neutral rotation. Compare through Selection Sunday for 2021–22 to 2025–26 and Dec 13 for 2026–27. AdjD is the replay's own opponent-adjusted estimate. The second target averages actual opponent points per estimated 100 possessions with venue adjustment and prior opponent offense relative to the league removed. It uses games with identifiable previous-season opponents.

Development used 2022–23 through 2024–25. The split-event candidate was examined on 2025–26 and partial 2026–27. The context-only alternative was then checked on 2021–22. The final halfway setting is exploratory and was chosen after reviewing results. No untouched season remains for this choice. Bootstrap samples teams within season, without explicitly modeling shared games.

Next test — freeze both rules and compare on games after Dec 13 with no retuning.
