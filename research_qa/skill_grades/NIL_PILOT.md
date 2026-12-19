# Stock Watch projection benchmark • 2026-12-19

Branch stock-valuation-pilot from 96c8d6e. Research only. No production prices, thresholds, website or schedules changed.

## Historical target

Use the 3,052 original ESPN-ID V4 prices in public/stock_watch/v4_preseason_2027_candidate.json. All 3,052 match the test NIL preseason field. These are estimates for 2026–27 from 2025–26 data. There are no verified transaction outcomes in this benchmark. Exclude placeholders, staff overrides and legacy prices from this target. Do not infer market appreciation by treating later model outputs as deals.

2,972 players at 364 schools had early box evidence through Dec 12, 2025. Predict log V4 with five folds holding out entire schools. Median absolute dollar error and rank correlation were $84,970 / .664 for minutes, points, rebounds and assists, $71,439 / .708 with box detail, $51,623 / .807 adding team and schedule context, $48,152 / .822 adding prior season. Mean absolute error still $196,698 for the last specification. Same-season V4 can use some of the same game data. The sample conditions on eventual V4 inclusion. This tests reproduction of a benchmark, not prospective dollar accuracy or generalization to unpriced recruits.

## Replay

Use existing Python skill-grade dependencies, Node and trusted historical Git snapshots. Run in private scratch with umask 077. nil_pilot.py expects four paths in this order.

1. Archive e5a1de3 research_data/staged/portal_game_logs containing games_*.json.
2. Archive ab341b1 public/stock_watch.
3. A scratch parent with train and test directories. In each archive public/portal_game_logs_2027 and copy public/nil_estimation_model_2027.json to nil.json. Use c18863e for train and 18f2a5a for test. Roster identity is 6a37b6f research_data/staged/roster_2027_fast_ready.json copied to roster.json. Run node archetype_inputs.cjs ESPN_REPO SYN_REPO DIRECTORY DIRECTORY/roster.json ESPN_SHA SYN_SHA DATE using full commits. Use cd146cf with 2026-12-07 and e006e23 with 2026-12-12. Retain the loader's original reference pins too. Only roles12.json enters the analysis. Creation feeds missing Dec 7 are excluded on both dates. The model uses behavior-based role labels without skill-grade overrides or historical fallback. It does not evaluate the full production V4.2 role history.
4. Archive ab341b1 public/portal_game_logs_2027 for later outcomes.

Use OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1. Train ridge regressions on 4,524 players for Dec 8–12. Test on 4,035 players for Dec 13–18 with team and athlete exclusions from fitting. Official NIL release changes between windows. Compare approaches on identical samples including zero production for missed team games. Endpoints are Game Score and minutes per team game. A short score window underrepresents defense, contract circumstances and future development.

Of these, 1,895 have original V4 labels. Opening + Stock Watch + box and schedule features gave 3.610 Game Score MAE vs 4.254 from Stock Watch alone. Adding 30 Synergy action counts scaled by minutes produced 3.617, role indicators alone 3.643 and both 3.652. Minutes MAE fell from 5.826 to 5.802 with actions. All-player paired team resampling showed no clear minutes gain. A role label may still be useful in a different specification.

The alternative price model excludes each test athlete's own historical target from fitting. Unrestricted transfer to 821 regulars raised median price from $340,399 to $568,884. Experimental anchored update uses minutes/(minutes+200) times the alternative log-price gap capped at a factor of four. Median $344,522. Both the cap and weight are exploratory. Do not deploy.

Price ranking against subsequent production for 1,895 V4 returners was .335 opening, .398 live, .464 unrestricted and .409 anchored. Paired team bootstrap of the anchored gain on fixed normalized ranks has a conditional 95% interval of −.0002 to +.0217. Excluding Dec 13, the publication day, kept 1,711 returners and correlations .333, .398, .464, .410. No independent market-dollar validation or full-season test. First extraction encountered missing Dec 7 creation categories and was rerun without them. Next task is a rolling test of a market-level-preserving update against additional unseen games, reporting errors separately by prior tier, role and minutes.
