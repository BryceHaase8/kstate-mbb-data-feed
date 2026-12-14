# Forward validation and sensitivity
2026-12-14 • research-skill-grades-20261212 • f34c338

Keep the current versions. Carry Interior Defense containment and Shot Selection mix as experimental components. No model, staff output, production or scheduler changes.

## Eight positive differences from the first comparison
Paired changes in Spearman correlation on the [same later sample](CHECKPOINT_20261214_BAYES_REVIEW.md), candidate minus current. Resample whole teams 2,000 times with tied ranks recomputed. Exploratory 95% ranges ignore opposing-team dependence, model fitting and selection across 20 tests. These are sensitivity checks, not independent replications. The last column uses an illustrative 20% candidate weight on national ranks with no grade recalibration.

|Skill|Change|Range|Blend change|
|---|---:|---:|---:|
|finishing|0.0176|-0.0269 to 0.063|0.0057|
|making|0.0288|-0.016 to 0.0736|0.0117|
|creation|0.0025|-0.0247 to 0.0291|0.0103|
|selection|0.1167|0.0787 to 0.1538|0.0396|
|decision|0.0074|-0.0143 to 0.0287|0.0069|
|interior|0.0352|0.0044 to 0.0652|0.0079|
|disruption|0.0057|-0.0397 to 0.0467|0.0024|
|dreb|0.0161|-0.0203 to 0.0532|0.012|

Shot Selection improved for future zone mix even after removing position means from ranks (.250 to .352). For realized points per attempt over the same 1,597 players, current, candidate and blend correlations were .1197, .1029 and .1211. Retain personal and contest context. Realized efficiency also reflects execution.

Interior Defense passed the original post increment checks on 779 players and 1,135 chances. Current and candidate predicted 46.56% and 46.61% rim attempts plus fouls against 46.52% observed. Event Brier loss was .24681 current, .24644 candidate and .24650 for an 80/20 probability mix. Neither grade nor candidate ranked points prevention well (−.026 and −.042). A containment result cannot establish points prevention.

Disruption went from −.013 to −.023 within teams. The team turnover target provides weak individual support. Creation also lost its edge within teams. Keep both intact.

## Three four-day windows
Use the Dec 12 archive, freeze fits Nov 30, rescore before each Dec 1–4, 5–8 and 9–12 block. Retune candidate pooling once on Nov 20 to Nov 30 to avoid lookahead. Matches are retrospective and some games overlap prior development. Each pair below gives current and candidate correlations with the event rates defined in the Bayesian review. The last columns give observed event percentages by starting grade below 45, 45–64 and 65+, then mean absolute grade changes for sparse and other players with later events. Sparse includes zero through the lower quartile of positive opportunities.

|Skill|End|Players|Current|Candidate|Low %|Middle %|High %|Sparse change|Other change|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|rim_defense|20261204|2404|0.078|0.113|79.19|80.48|81.03|2.76|3.98|
|rim_defense|20261208|2647|0.132|0.187|78.99|80.83|81.86|3.21|3.92|
|rim_defense|20261212|1981|0.123|0.13|79.38|81.46|81.99|2.79|3.52|
|disruption|20261204|2408|0.152|0.159|15.84|16.93|19.35|3.67|5.0|
|disruption|20261208|2649|0.11|0.131|16.37|17.68|18.81|3.64|5.46|
|disruption|20261212|1991|0.089|0.105|16.16|17.57|18.07|3.65|4.94|
|offensive_rebounding|20261204|2350|0.331|0.344|2.51|5.24|9.81|3.93|2.65|
|offensive_rebounding|20261208|2481|0.351|0.348|2.69|5.32|9.72|3.88|2.64|
|offensive_rebounding|20261212|1875|0.398|0.396|2.45|5.5|10.35|3.46|2.45|
|defensive_rebounding|20261204|2306|0.265|0.253|10.33|13.53|17.99|3.79|2.82|
|defensive_rebounding|20261208|2499|0.283|0.273|9.98|13.45|18.52|3.91|2.98|
|defensive_rebounding|20261212|1875|0.315|0.321|9.54|13.13|18.29|4.06|2.66|

All 12 grade-band checks were ordered. Defensive Rebounding won only one window for the candidate and had larger sparse movements. Rim and disruption candidates won all three on shared lineup outcomes. Individual attribution remains unresolved.

## New games and replay
ESPN f58924d added 243 Dec 13 box rows, with 240 matched positive-minute rows from 12 games. No new shot locations, verified lineups or Synergy after Dec 12. Frozen grade vs candidate correlations on the new boxes follow. The last four use individual per-minute box proxies, so comparison to team or opportunity outcomes is limited.

|Skill|Players|Current|Candidate|Blend|
|---|---:|---:|---:|---:|
|shooting|145|0.205|0.182|0.236|
|threat|240|0.496|0.487|0.504|
|playmaking|240|0.363|0.366|0.367|
|security|225|0.069|0.139|0.093|
|rim|240|0.27|0.047|0.249|
|disruption|240|0.114|0.097|0.115|
|oreb|240|0.349|0.35|0.359|
|dreb|240|0.267|0.275|0.282|

All four scripts passed using private inputs from the previous review, cached interior data and the additional game-log archive LATEST. Use the same environment variables, with NEW through Dec 12. No additional multi-date native replay yet for skills 1–16. No live refresh test.

```
node validate_post.cjs "$REPO" "$SYN" > "$D/posttest.json"
python validate_context.py "$D" "$OLD" "$NEW"
python validate_pairs.py "$D" "$OLD" "$NEW" "$LATEST"
OPENBLAS_NUM_THREADS=1 python validate_windows.py "$NEW"
```

Next task — replay the frozen offensive and Synergy grades on the next independent matched shot and action window, including the two experimental components.
