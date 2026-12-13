# 03 Finishing v0.1 • 2026-12-13
Research branch research-skill-grades-20261212, implementation cd68e84381a0a5e84a8565d44084b61fbc07f96b. Experimental DI only. [Methods](RESEARCH_METHODS.md) and Phase 1 dictionary skill 3. Historical rim FG% persistence .568 vs rim attempt share .876 in differently selected cohorts. Keep conversion separate from rim pressure.

ESPN f83b6961d06270bcdd20068c131fa5a612df60ce, Synergy e4d71d726cb5a88cef166ea96064e8c9bde6547c. With both pins in local Git histories, run here with sibling synergy-data-feed clone named syn.

```sh
node pbp_extract.cjs --self-test
node synergy_extract.cjs --self-test
node finishing_v01_test.cjs
node finishing_v01.cjs ../.. ../../../syn
```

4 + 6 + 15 assertions passed, national counts reconciled and repeat results matched. CLI aggregate only. run(load(root,syn)).players for authorized private review.

## Definition
Estimate conversion given a verified Rim attempt. Beta-binomial posterior blends direct makes/attempts with a prior centered at training rim conversion. Prior mean varies with stabilized 2023–26 DI two-point accuracy relative to peers. Fit slope, smoothing and prior strength by early training marginal likelihood grid search. Historical twos are a proxy only. No current box shots added. No explicit adjustment for opponent, shot mix, age or transfer. Return direct evidence weight, evidence label, PBP availability, probability, grade and separate national midrank. Weight is not a confidence interval. Provisional scale uses shooting-style anchors on 952 early training players with ≥10 rim attempts, not a frozen historical reference.

All 128 shot and 128 game-log shards. 1,682 verified games of 1,724 in shot source. 37,688/59,846 at rim. 5,587 graded, 4,259 direct (2,310 with ≥10), 510 history only, 818 population only. 841 have no shot record, 487 have shots but no rim attempts. Min/p10/p25/p50/p75/p90/max 16/32/44/52/59/72/100. Two 100s. Only 76 had ≥50% direct weight. Of 121 grades ≥90, 15 had fewer than ten attempts including seven history-only. Treat these as uncertain projections. No evidence of individual ability for population-only players.

Separate descriptive fields for assist ID share of makes and six reports. Usable profiles for drive rim PPC/frequency 3,647, two-point splits on cuts 3,638, rolls 1,812, isolation 2,129, offensive rebounds 3,384 and transition 4,032. Missing assist ID cannot establish self-creation. No assisted-attempt denominator, dunk classification or linked play type. Overlapping reports do not enter the likelihood or holdout.

## Time-forward diagnostic
Fit on 2,889 players with attempts through Nov 21 2026 in athlete shards 0–95. Evaluate on shards 96–127 using early estimates against later shots through the pinned snapshot. Full roster estimates then use all observed attempts. 929 players, 7,173 attempts. Per-shot Brier (lower better) pooled .232707, early raw with pooled fallback .261895, fitted common prior .231535, history prior .230598. Paired difference vs common −.000937 (approximate player-clustered 95% interval −.001775 to −.000100, conditional on fit, ignores team/game dependence). Player MAE 20.89 pp vs 21.11 pp. Predicted minus observed +.34 pp overall. No early attempts subgroup 77 players, 234 shots, +5.05 pp bias, interval for Brier difference includes zero. Partial season, roster selected at snapshot, no cross-season validation. Preserve this as a used test set.

Next task — validate historical-prior extremes on a fresh dated sample before finalizing Finishing. No production changes.
