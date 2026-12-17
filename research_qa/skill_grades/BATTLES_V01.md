# Efficiency and Possession Battle · first modeling pass

Research branch `battle-grades-pilot` from 8aacd12. No changes to the feed or site. The live 20-grade model includes the five opportunity changes from PR 38.

## Targets and audit

Use the site's 0.44 convention. True shot attempts A = FGA + 0.44 FTA, true shooting u = points / (2A). With opponent B and v, the raw battles are u − v and A − B. Their score contributions (u − v)(A + B) and (A − B)(u + v) sum to the final score difference. These are accounting identities. Model TS in percentage points and net attempts per 100 estimated possessions, averaging each side's TSA + player turnovers − individual offensive rebounds for pace. Team events and special free throws can make this proxy imperfect. Keep raw game TSA differences for staff analysis.

Through Dec 16, 2026, 1,539 lineup games passed upstream checks. Removed 69 with unresolved identities and 12 with scoring or attempt discrepancies. The remaining 1,458 games across 363 programs supplied 52,123 game-specific ten-player combinations. Reconstruct substitutions in clock and source order. Verify individual time, on-court points, attempts and free throws against recorded splits. Each lineup's exposure is half clock share and half pooled attempt share. This keeps 2,603 zero-clock combinations with shots, often between free throws. Contributions sum exactly to both game targets. A 55% TS reference cancels at game level and can affect player attribution.

## Estimation

Use only prior games at each cutoff. Stabilize individual per-minute shot load, scoring surplus, rebounding, turnovers, assists, steals, blocks, fouls and FTA with 160 minutes of DI averages. Include 35% of prior-season minutes capped at 150, linked by athlete. Fit ridge weights for the box prior using Nov 20 features against Nov 21–Dec 1 results. Fit signed player effects for all ten players and a venue proxy simultaneously. Combined ridge shrinks those effects toward the individual prior. Separate team effects were tested after the first holdout read. This variant is exploratory.

649 early games, 360 for learning the prior, 209 for choosing penalties through Dec 7 and 240 later games Dec 8–16. These estimates condition on actual rotations and exposure in later games. They do not forecast playing time. Listed home/away can misclassify neutral floors.

|Model|TS RMSE|TSA/100 RMSE|Within TS correlation|Within TSA correlation|
|---|---:|---:|---:|---:|
|Venue only|12.504|12.179|—|—|
|Team ridge|11.067|11.190|—|—|
|Individual stats|10.826|11.500|.0132|.0887|
|Lineup ridge|11.233|11.298|.0221|.1100|
|Combined|10.566|11.043|.0133|.1081|
|Combined plus team|10.388|10.943|.0131|.0949|

Within-game test subtracts each game's average differential, then aggregates signed observed and predicted deviations over each player's on-court exposure. 2,011 players exceeded half a game of held-out exposure. This checks lineup associations and cannot isolate causal contributions. Game bootstrap 95% ranges for team minus combined RMSE were +0.128 to +0.864 TS points and −0.130 to +0.442 TSA/100. Repeated teams limit inference. Possession effects have more player signal, while TS differences remain heavily team-dependent.

Private combined-model outputs cover all 5,595 keys. 5,006 had verified exposure, 397 relied on stats only, 192 defaulted to neutral. Experimental grades use a normal CDF centered at zero with scale estimated from players with two game equivalents. Recalibrate and freeze before considering publication. No Synergy inputs in this pass. Box priors omit screening, shot difficulty and assignment context.

## Reproduction

Use a private scratch folder with data and public archives at f671586, the portal roster matching skill-grades-feed 2b5dced in data/roster_2027_advanced.json, the existing scripts/publish_2027_advanced.py loader and a historical season CSV with 2026 rows. Run from research_qa/skill_grades with NumPy and SciPy. Use only locally produced pickle files.

```
python battle_data.py ROOT LOCAL_CACHE
python battle_test.py LOCAL_CACHE
OPENBLAS_NUM_THREADS=1 python battle_fit.py LOCAL_CACHE HISTORY_CSV PRIVATE_OUTPUT
```

Tests passed on all admitted games, including sign reversal, score reconciliation, lineup uniqueness, exposure sums and future box exclusion. Repeated grade calculations matched. No automated deployment.

Next task — test possession attribution on unseen weeks against offensive rebound, defensive rebound and turnover opportunities, with role and team effects separated. Require within-team predictive evidence before promoting player grades.
