# Three Stock Watch estimates | V5.8
Dec 20, 2026 · stock-valuation-pilot · base 11be991 · data revision 5bc1f4b through Dec 19. Research only. V5.5 and the frozen comparison remain unchanged.

- History uses up to three full seasons of V4 estimates, weighted geometrically by minutes / (minutes + 300) and 0.65 per year of age. Seasons under 100 minutes are excluded. 2,629 of 5,305 players lack eligible history.
- Season only combines two date-matched models trained on log 2025–26 V4 estimates with five player folds. Both use current production and team and schedule context. One includes individual matchup context. Each athlete's own price is excluded from fitting their season estimate.
- Projected market moves opening value toward available history by up to 35%, then blends in season value on a log scale. Current weight equals minutes / (minutes + prior minutes). Default 225, sustained breakout 45, provisional or school prior 100, proven role decline 400. These are research assumptions.

## Development replay
Spearman correlation with subsequent Game Score per team game including missed games. Dates reused for development. V4 estimates are proxies. No verified deal prices or remaining eligibility adjustment.

|Estimate|Dec 8–12 (4,539)|Dec 14–18 (3,697)|
|---|---:|---:|
|V5.5|.4128|.4213|
|Season only|.4965|.4823|
|Projected market|.4444|.4538|
|National total preserved|.4451|.4544|
|Capped and total preserved|.4147|.4274|

The raw blend reduced national value by 9.33%. Scaling the larger side of changes toward existing prices preserved the total but left 30 moves over $1M. Capping ordinary moves at 10–20% up to $250k and sustained breakouts at 125% up to $500k before balancing reduced gains. Team-resampled 95% intervals for capped improvement were [−.0012,.0050] and [.0025,.0098]. Breakout results were mixed.

Only 38 of 570 functional bigs with 150+ minutes took at least four threes per 40 and cleared 35% after shrinking toward national shooting over 50 prior attempts. A 10% premium added little. Shooting regression alone gave inconsistent gains. Neither change is recommended from these tests.

## Verification
Run python -m unittest test_nil_v58 test_nil_stage test_nil_holdout (12 passed). Run python nil_v58.py with the historical directory, Stock Watch directory, outcome game logs, dated V4.2 profiles JSON and chronological Dec 7, 13 and 20 snapshot roots as positional arguments. End-to-end replay passed, 4,729/4,729 active scored, 4,583 adjustable. Protected and held prices unchanged. No test failures outstanding. Daily carry and independent validation remain untested for V5.8.

**Next step** — Replay consecutive daily snapshots with a check that players without a new appearance retain their last published price.
