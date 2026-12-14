# Lineup combinations · V8 staging

This cumulative patch uses the original Portal_V8_ARCHETYPES_TRAITS_TEST.zip. Extract the download, open Build.html, select the original ZIP and build a private staging archive. Keep the baseline ZIP intact.

## How to read Team Strengths

Assign 200 minutes with no more than 40 per player. Under Lineup combinations, expand any row to see who qualifies and how many minutes they were assigned. Change the minimum grade from 55 to 80 in five-point steps. The default 65 is a staff planning choice. It is not a validated cutoff.

| Question | Requirements for different players |
|---|---|
| Can a primary creator play with three shooters? | One primary creator and three other players meeting the 3PT Threat minimum |
| Can two creators play together? | Two primary or secondary creators |
| Is there a roll partner? | One creator and a separate primary or secondary Roller |
| Can we defend two perimeter players with a rim protector behind them? | Two Perimeter Defense grades plus one Rim Protection grade |
| Can we pair a rim protector with another rebounder? | Rim Protection and Defensive Rebounding |
| Can we pair perimeter and rim defense? | Perimeter Defense and Rim Protection |

The minimum applies only to skill grades. A player can fill different jobs at different times. Each player fills at most one job in a combination at any instant. Minutes represent a ceiling on confirmed combinations. They are independent scenarios, not additive, do not enforce positions, and do not claim that these units have played together. Missing jobs are flagged in the expanded row. A dash means a required input is unavailable for the entire rotation.

The computation partitions the game into time with and without a qualifying unit. A maximum-flow feasibility test fills all 200 assigned minutes, using separate player capacity constraints in both periods and five slots on the floor. Binary search finds the greatest feasible whole minute. Testing used independent linear programming over every five-player subset for 100 random rotations and four edge cases, with reversed player and role order too.

## Example from the December 13 fixture

Auto-fill, 200 minutes, grades through Dec 12 and roles through Dec 13. Values can change with assignments, evidence and daily refreshes.

| Confirmed maximum minutes | 55 | 65 | 80 |
|---|---:|---:|---:|
| Primary creator + three shooters | 30 | 2 | 0 |
| Two creators | 20 | 20 | 20 |
| Creator + roller | 40 | 40 | 40 |
| Two perimeter defenders + rim protector | 34 | 0 | 0 |
| Rim protector + rebounder | 40 | 37 | 16 |
| Perimeter defender + rim protector | 40 | 18 | 0 |

## Forecast test

The historical feeds lack equivalent archived Synergy grades and archetypes. This is a test of analogous roster patterns only. Using prior-season ESPN logs, take the top quartile of stabilized per-40 assists, threes made, steals, blocks and defensive rebounds as rough availability indicators. Steals are a particularly limited perimeter proxy. Use the position-neutral [defensive replay](DEFENSE.md) with translated minutes. Derive simultaneous coverage for passer plus three shooters, two passers, steals plus blocks, and blocks plus defensive rebounds. The roller combination and the exact two-perimeter requirement were not tested historically.

For each outcome year, train only on earlier outcomes starting with 2021–22. A fixed ridge regression calibrates roster estimates for projected offense, projected defense, prior defense, transfer share and known player count. Compare adding individual indicator minutes against also including the paired coverage measures. Both regressions use the same controls. Targets are the replay's reconstructed efficiencies. No fitted forecast adjustments were added to the site.

| Mean absolute error per 100 possessions | Indicator minutes | With combinations |
|---|---:|---:|
| Offense, 866 completed team-seasons (2023–24 through 2025–26) | 3.4841 | 3.4800 |
| Defense, same sample | 3.0379 | 3.0434 |
| Offense, 317 high-turnover team-seasons | 3.4789 | 3.4731 |
| Defense, same subgroup | 2.9599 | 2.9673 |
| Offense, 268 teams through Dec 13, 2026 | 3.5528 | 3.5625 |
| Defense, same partial sample | 3.5836 | 3.5826 |

Completed-season paired error reduction intervals from 3,000 team-cluster bootstrap draws were −0.0091 to +0.0173 offense and −0.0105 to −0.0003 defense. Changes were tiny and inconsistent across years. The 2023–24 and 2024–25 outcomes were previously used to develop the underlying transfer rules. Treat this as exploratory. The ESPN manifest still ended Dec 13, so a fresh prospective defense check remains pending.

Reproduce with Node 22+ and Python (NumPy, pandas, scikit-learn, SciPy). Follow DEFENSE.md with the original 210c9ed app.js, then run interaction.py on regenerated defense.json and overlap_test.py. Chromium staging tests verified threshold changes, preserved forecasts, transfers, 200 minutes, zero minutes and panel width at 390px. The browser installer output matched the Python build across all 440 files. No production deployment.

Next test — compare dated grade and role combinations against later verified five-player stints once enough matched history accumulates.
