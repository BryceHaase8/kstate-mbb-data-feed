# Internal Bayesian review, first forward comparison
2026-12-14 • research-skill-grades-20261212 • 2cec23b

Keep all current research versions. The candidate improved on raw rates in 20/20 measures but ranked later outcomes better than existing grades on only 8/20 overall and 12/20 for sparse exposure. No blanket adjustment to grades. All 5,587 profiles passed the grade-only contract with 20 integers from 0 to 100 each, including 382 without positive matched box minutes. No public outputs changed.

## What the comparisons mean
Estimate DI, then position, then individual component means with exposure-weighted empirical Bayes pooling. Select both pseudo-exposures by predictive loss from Nov 25 to Dec 11 for ESPN and early Dec 7–9 snapshots to Dec 10 for Synergy. Freeze them before evaluating Dec 12 ESPN games or Dec 10–12 Synergy increments. Synergy corrections can resemble new events. Exclude invalid increments and missing baselines. For Decision Making freeze the Dec 7 primary family and cross-fitted destination values. Use exact reconciled shot totals for zone measures. Defensive events share lineups and games.

The last column is the percentage reduction in exposure-weighted player-rate squared error versus raw rates with the same empty-data fallback. Median 11.66% overall, 28.15% among the lowest quartile of positive exposure per measure. Compared with the pooled position prior alone the median gain was only 1.35%, with no gain for disruption. Rank columns are unweighted Spearman correlations with later outcomes. These are component checks. They cannot establish full-grade calibration, particularly for opportunity, contest, role, team and shot-quality effects. One short window, no significance claims.

|Measure|Later players|Current rank|Candidate rank|Error reduction %|
|---|---:|---:|---:|---:|
|3PT conversion|1347|0.149|0.066|8.92|
|Threes made/min|1995|0.498|0.478|3.26|
|Rim conversion|1110|0.074|0.091|14.35|
|Short paint and midrange conversion|1097|0.063|0.033|17.79|
|Points above zone expectation/shot|1597|0.102|0.131|10.33|
|Rim attempts/min|1813|0.396|0.393|5.39|
|Unassisted makes/min|1813|0.361|0.364|5.34|
|Assists/min|1995|0.391|0.381|6.89|
|Zone expected points/shot|1597|0.314|0.43|7.34|
|Peer destination margin|1394|0.254|0.262|7.47|
|Negative turnovers/load|1874|0.086|0.086|13.64|
|Assisted makes/min|1813|0.284|0.28|5.73|
|Points/screen|1228|0.075|0.053|18.42|
|Points/post-up|426|0.104|0.103|21.81|
|Drives without rim or foul|1688|0.025|0.02|14.88|
|Posts without rim or foul|779|0.062|0.097|26.12|
|Opponent shots without rim make|1186|0.082|0.079|13.0|
|Turnovers per shot or turnover|1188|0.068|0.074|18.62|
|Offensive share|1122|0.393|0.393|14.66|
|Defensive share|1124|0.337|0.353|8.66|

## Cohorts and limits
Among 1,522 same-team players, 1,583 team changers and 2,482 without linked positive 2026 minutes, median gains vs raw were 9.91%, 10.61% and 13.62%. Unlinked includes more than freshmen. Below 60 positive minutes, 19 measures had at least 30 later players and all improved over raw. Discounted previous-season evidence separately reduced transfer error by 0.23% for 3PT conversion, 0.75% for threat, 2.50% for assists and 2.65% for security. Same-team assist error rose 0.43%. No prior-year experiment for other measures.

At 200+ matched minutes, inferred low usage had median grades of 39 for screening (37 players) and post (724). Unknown coverage retained median 55 (26 and 25). Missing reports provide no direct later efficiency test. Do not interpret the selection result as evidence to ignore shot context. Disruption needs a stronger individual test than team turnover frequency.

## Reproduction and checks
Use private scratch directory D. Export ESPN f83b696 and 18f2a5a as OLD and NEW including roster, public logs and shots, verified games, advanced player box and publisher script. Copy OLD/data/current_player_season_stats.csv to D/history.csv. REPO and SYN are Git repositories with pinned ESPN and Synergy objects through e006e23 respectively.

```
node bayes_inputs.cjs "$REPO" "$SYN" > "$D/inputs.json"
node bayes_decision.cjs "$REPO" "$SYN" > "$D/destination.json"
python bayes_events.py "$OLD" "$NEW" > "$D/events.json"
python bayes_review.py "$D" "$OLD" "$NEW"
```

National run, zero-exposure fallback, unchanged estimates without new exposure under frozen priors and decision_v03_test.cjs passed. Fresh first 16 inputs matched cached rebuild byte for byte. Final four replayed from archives. Full component-level tuning, multi-window calibration and scheduled refresh remain unverified. No deployment.

Next task — run a multi-window validation of the frozen grades against native skill outcomes, checking calibration and grade movement by exposure before choosing replacements.
