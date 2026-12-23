# Impact V4 | First chronological test
Dec 23, 2026 · impact-v4-audit from 2721ff5 · offline only.

The [V3 method](https://github.com/BryceHaase8/kstate-mbb-data-feed/blob/2237af9/research_qa/IMPACT_V3_RESULTS_AND_METHOD.md) uses a historical Torvik BPM proxy plus a shrunk luck-adjusted lineup residual. Prior team offsets duplicated team controls. The 2025 RAPM incremental test failed at 8.16% minute coverage. The 2026 retrospective model used full-season shooting information. Exclude those future inputs in a live replay. The site blends V3 with a smoothed current box proxy. Roster projections remain separate.

At 3a445a8 the current ESPN feed had 2,747 verified games. Advanced manifests listed 2,218 source games with 2,166 verified shot games and 1,764 verified on/off and position games. Partial coverage requires explicit missingness. The skill workflow schedules Synergy pulls twice daily. Historical as-of completeness of Synergy, roles and grades is unverified. None enter this run.

## Design
Score games Dec 8–13 and Dec 14–22 using data through Dec 7 and 13. Train on earlier seasons only starting 2021–22. Historical logs are retrospective date slices. Current test uses archived as-of snapshots. Require paired box scores matching points and 190–300 team minutes. Estimate possessions by averaging team FGA + 0.44 FTA − offensive boards + turnovers. Estimate home and opponent-adjusted team strength with regularization. Predict each side's points per 100 with ridge. Player inputs are minute-weighted early rotation aggregates, 120-minute shrinkage on rates, previous-season rates and role. Games played have no separate coefficient. Missing prior rates use population means. Offense adds the scoring team's player features and defense adds its opponent's. Scores are team forecast diagnostics only. Division I opponent adjustment cannot identify individual causal effects. Site home flags may include neutral games.

Mean absolute margin error per 100 possessions, lower is better.

|Season ending|Games|Context|Box only|Context + offense|Context + defense|Combined|
|---|---:|---:|---:|---:|---:|---:|
|2025|503|14.320|14.437|13.949|13.943|13.601|
|2026|490|14.292|14.952|13.938|14.337|13.925|
|2027|600|15.173|15.901|14.868|15.303|14.855|

Paired improvement vs context across 1,593 games was 0.460 combined, 0.341 offense and 0.056 defense. Exploratory game bootstrap 95% ranges were [0.246,0.676], [0.209,0.473], [−0.065,0.175]. Repeated teams make these ranges approximate.

Separate site comparison calibrated home and team gaps on 226 games Dec 8–13, tested 374 games Dec 14–22. Minute-weighted V3 alone 16.059, context 14.659, context plus V3 15.042, combined V4 14.917, combined plus V3 15.273. Recalibration and smaller window explain why this differs from the season table. No claim of player ranking accuracy, transfer portability or point-scale validity.

## Reproduction
Use archived ESPN logs e5a1de3 and current logs 3a445a8. Prepare a private fixture folder with 07 and 13 directories containing public/portal_game_logs_2027 and f07.json and f13.json from public/portal_factual_data.json at c18863e and f58924d respectively. Use prior.json from the site's configured all-ready V3 feed. Run node impact_v3_reference.cjs SITE FIXTURES then python impact_v4.py PAST_LOGS CURRENT_LOGS FIXTURES. The reference uses the site's JS with ESPN records and omits bundled fallback history. No reusable player exports in git.

Three unit checks and full replay passed. No outstanding execution failures. Lineup, transfer and position-stratified validation remain unrun.

**Next step** — Validate individual offensive and defensive estimates against later verified lineup possessions, with team context held fixed and separate results by role and sample size.
