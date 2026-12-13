# 17 Rim Protection v0.1
2026-12-13 • research-skill-grades-20261212 • be16d2b

Provisional development version. Use rim_defense_v01.py load, fit and score with full roster, frozen parameters and explicit YYYYMMDD. No production changes. Keep raw inputs, player results and fitted parameters private.

## Measures
Use ESPN publisher shot locations and replay substitutions. Of 1,367 lineup-verified games through Dec 11, retain 1,231 with ten distinct matched athletes, active shooter and exact player-level defensive FGA, rim attempts and makes on court. Exclude 83 for identity, 44 for shooter/active lineup and nine for substitutions. 144,083 attempts, 43,737 rim attempts. Box logs include games outside this sample.

Fit two regularized linear probability models for opponent rim share of FGA and makes conditional on rim attempts. Include all ten players with separate offensive and defensive terms and team terms on both sides. Use Nov 1–20 features and Nov 21–30 outcomes to select penalties and jointly calibrate lineup signals, stabilized blocks and fouls per 40 (100 prior minutes) and context. No raw on/off addition. Block rate is all blocks per minute, not individual rim block percentage. Fouls received negligible weight. Lineup evidence contributed to attempt deterrence. Blocks carried finishing suppression. No individual contest attribution.

Combine player effects via first-order reduction in rim makes per 100 opposing FGA, weighting change in each rate by the other rate's national mean. This excludes free throws and replacement shot value. Freeze asymmetric reference knots on Nov 30 players with 100+ minutes and 100+ opposing shots. Zero estimated effect grades 55. Symmetric trial saturated 95 at 100, revised scale 14. Scale revision used observed distribution. Observed flag also requires 30+ rim attempts. Grades 90+ without observed status have highLimited set.

## Forward checks
Dec 1–11, 317 games and 36,948 attempts including 11,654 at the rim. Brier loss for rim share .214692 vs .214733 team context and .214724 blocks with context. Both paired game bootstrap intervals include zero. Finishing .232774 vs .233145 team context (95% difference −.000707 to −.000061), matching blocks with context. Both baselines include offensive player and team terms. No proven improvement over blocks alone with context.

Frozen player grades below 45 vs 65+ were associated with 33.4% vs 30.2% rim share, 63.0% vs 61.8% rim conversion, 21.0 vs 18.7 rim makes per 100 FGA. Player exposures overlap. Separate within-team/game comparison counts shots once. Across 369 team-games with lineups both with and without a 65+ defender, harmonic exposure weighting gave 2.69 fewer rim makes per 100 FGA with one or more (2,000 game resamples, 95% interval 1.15–4.25 fewer). Opponent rotations, scheme, score and selection can still confound results.

Synergy e006e23 through assumed Dec 12, supporting comparison only. Among observed players below 45 vs 65+, big-matchup rim frequencies 48.8% vs 42.4%, rim PPC 1.38 vs 1.23. Drive rim frequencies went the other direction (34.4% vs 37.6%), rim PPC 1.16 vs 1.07. PPC weighted by estimated attempts, not FG%. No pooling or independent validation claim.

5,587 grades, 2,656 observed, 2,173 limited, 380 box only and 378 neutral 55 with no rank. Median 54. 88 highLimited. Recheck small samples and new opponents during joint validation.

## Reproduction
From the repository root, archive f83b6961d06270bcdd20068c131fa5a612df60ce paths scripts/publish_2027_advanced.py, data/advanced_2027_pbp/games, data/advanced_2027_verified_games, data/advanced_2027_player_box.csv.gz, data/roster_2027_advanced.json and public/portal_game_logs_2027 into a private directory preserving paths. From this checkpoint directory run the following with private paths and NumPy/SciPy.

```sh
node rim_defense_context.cjs ../.. "$SYN" > "$PRIVATE/context.json"
OPENBLAS_NUM_THREADS=1 python3 rim_defense_test.py "$ARCHIVE" "$PRIVATE/context.json"
```

National replay, exposure reconciliation, future isolation, neutral grades, limited flags, prediction checks and both extraction suites passed.

Next task — develop 18 Defensive Disruption.
