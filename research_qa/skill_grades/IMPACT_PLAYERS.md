# Impact V4 | Individual lineup study
December 23, 2026 · impact-v4-audit from 155ebcc · research only

**Decision** — Keep the live total. Test the offensive and defensive split on fresh games before releasing it. No change to roster projections.

## What the estimates mean
The candidate holds the site's V3 total fixed. Starting at half of that total on each side, add one eighth of the fitted offensive minus defensive box estimate to offense and subtract it from defense. A positive defensive estimate is favorable. The tilt uses lineup-trained box coefficients, with rates stabilized over 120 prior minutes. The quarter-strength choice followed inspection of these development results. The estimates inherit V3's scale. They are not independently calibrated points above replacement.

## Validation
Reconstruct substitutions with the production five-player and box verification rules. Accept only games passing a fresh replay. Of 2,218 input games, 1,749 passed and 1,471 survived additional checks on paired teams, dates, plausibility and nonnegative opportunities. Use unique combinations of ten players grouped by game and scoring side. Estimate possessions as FGA + 0.44 FTA + turnovers − offensive rebounds. Exact possession boundaries, team rebounds and garbage time are limitations.

Fit joint ridge regression for offensive and defensive lineup contributions on possession-weighted deviations from each game-side mean. Center both outcome and indicators. This removes fixed team/opponent and game effects, including home court. The test evaluates differences within games given actual lineups. It cannot identify absolute team strength or the effect of a transfer. Use only games available by the cutoff with matching archived PBP blobs. Box and roster validation metadata come from the final archive and may include corrections. Players unknown at cutoff contribute zero. Historical V3 uses the existing site implementation with archived factual inputs.

|Cutoff|Training games|Later games|Equal split gain|Candidate gain|
|---|---:|---:|---:|---:|
|Dec 7|1,040|164 through Dec 13|0.1351%|0.1572%|
|Dec 13|1,191|257 through Dec 22|0.1927%|0.2047%|

Gain is the percent reduction in possession-weighted squared error versus equal teammates. Across 421 games and roughly 57,257 estimated offensive possessions, full-strength box estimates scored −0.4480%, lineup coefficients alone −0.0074%, box plus direct lineup residual −0.4723%, quarter-strength box +0.1072%, equal V3 split +0.1702%, candidate +0.1861%. The paired 95% interval for improvement over equal V3 spans −0.0259 to +0.0556 percentage points (1,500 game resamples). Shared teams and model selection make it exploratory.

For the Dec 13 test, 2,683 players had at least ten units of within-game exposure on each side (sum of possession weights times squared centered presence). Within-team score vs later centered lineup outcome rank correlations were 0.064 offense and 0.041 defense. Defense by listed position was 0.032 guards, 0.012 forwards and 0.222 centers (only 149). By prior minutes below 100, 100–199 and 200+ it was 0.022, 0.046 and 0.043. These associations include teammate effects. Position is a proxy for role.

## Reproduction
Use the [first replay fixtures](IMPACT_V4.md), with the Dec 23 factual file as current.json. Save git ls-tree REV:data/advanced_2027_pbp/games as tree07, tree13 and tree22 using c18863e, f58924d and 3a445a8. In a disposable export of 3a445a8 apply impact_observe.patch to scripts/publish_2027_advanced.py using git apply. Keep the production checkout untouched. Run impact_lineups.py EXPORT FIXTURES/lineups.jsonl, node impact_v3_reference.cjs SITE FIXTURES and python impact_player.py FIXTURES. Use panel(root,22,verified(root)) for local current estimates. Keep all derived individual rows private.

Alternative outcome counting each second chance separately on identical groups retained the ordering (0.1839% vs 0.1513%). Five tests and replay passed after correcting a report indentation error. All 5,334 current splits reconcile. Independent future validation and Synergy matchup joins remain untested.

**Next step** — Freeze this split and compare it with an opponent and assignment-aware defensive alternative on unseen games.
