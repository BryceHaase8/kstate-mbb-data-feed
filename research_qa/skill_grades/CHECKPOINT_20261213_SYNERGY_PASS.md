# Six-grade Synergy comparison
2026-12-13 • research-skill-grades-20261212 • implementation 4ea4211 • base b441b45. Research only. Preserve all previous versions.

Run from here with both repositories and pinned history available.

```sh
node --max-old-space-size=5000 synergy_pass_test.cjs ../.. ../../../syn
node --max-old-space-size=5000 synergy_pass.cjs ../.. ../../../syn
```

Both commands print aggregates only. Privately use synergy_pass_data.load, synergy_panel.panel and synergy_pass.run in sequence. Keep models, individual results and reports private. The scorer accepts a fitted offset model separately. This pinned research replay does not schedule updates.

## Design
Use the ESPN pin in synergy_pass_data and four Synergy pins in shot_context_data. Latest grades use ESPN through Dec 11 and Synergy through Dec 10. Up to 28 reports. No SSQ or SSM. Keep provider counts separate. A compatible marginal split must fit ESPN makes and misses. Play-type 2s are role proxies. They can include shots outside the target zone. Drive and screen rates use provider denominators. Rounded percentages only approximate reliability for points per chance. Missing reports give zero adjustment. Zero current exposure retains the baseline, including zero 3PA for both three-point grades.

- Shot Making blends the v0.1 forecast with v0.2 standalone play, contest, creation and assisted adjustments. Ridge on original units with negative weights removed and total capped at one. An earlier standardized unrestricted experiment moved one player 44 points and was discarded. Only play retained positive weight in any fold. All four signals remain available for review.
- Pressure uses rim access by drive direction and start, foul frequency, pick-and-roll roles, deep posts and 2PA shares from cuts, rolls and offensive rebounds. Finishing uses corresponding scoring efficiency.
- Threat adds movement, dribble, unassisted, contest and play shares to the existing location-aware estimate. Shooting adds play-type and unassisted conversion. Midrange adds drive floater and post hook efficiency with movement and dribble 2PT conversion.

Fit residuals against future performance with exposure-weighted ridge, penalty equal to training weight. Require 30 observed training profiles per input. Outside Shot Making, center and standardize on observed training rows, clip at three SD and multiply by n/(n+20). These are exploratory regularization choices. Keep existing grade scales. Use four athlete folds across all dates. Assess Dec 9–11 outcomes from inputs ending two days earlier. Cross-player tests reuse dates across folds. The separate Dec 11 check trains offsets only on Dec 9 outcomes and excludes held athletes. Creation and assisted reports first cover the Dec 9 cutoff so those terms have no chronological training sample. Model development reused these games.

## Results
All 5,587 profiles scored in each column. Available counts indicate usable inputs. Moves compare with the baseline, using v0.1 for Shot Making. Lower error wins. Use exposure-weighted RMSE for excess points per 100, attempts per 40 and makes per 40. Use Brier score for the three conversion skills, evaluating Midrange by zone.

|Candidate|Available|Moved / max points|Across players, baseline → candidate|Dec 11, baseline → candidate|
|---|---:|---:|---|---|
|Shot Making .3|4617|10 / 1|47.626976 → 47.627040|48.601632 → 48.601632|
|Rim Pressure .3|4773|2727 / 5|3.244339 → 3.238989|2.950868 → 2.947706|
|Finishing .3|4135|1104 / 3|.229030 → .229011|.223448 → .223387|
|3PT Threat .6|3342|1022 / 4|1.917414 → 1.916920|1.862529 → 1.860576|
|Midrange & Touch .3|4011|1876 / 3|.235533 → .235548|.2400545 → .2400549|
|3PT Shooting .6|4168|2622 / 7|.227113 → .227055|.230306 → .230258|

Shot Making .2 scored 47.641942 and 48.651390. Only Pressure had an approximate paired 95% squared-loss difference interval wholly below zero (−.0620 to −.0074). Intervals cluster by athlete conditional on fit and omit shared-game effects and multiple testing. Removing all-drive rim frequency raised Pressure RMSE to 3.240556. Removing spot-up conversion erased the Shooting gain. These are single-term removals with other coefficients fixed. No promotion on three dates.

National replay, synthetic checks, no-exposure fallback and held-fold outcome perturbation passed using the cached panel. Six existing suites passed 97 assertions. The joint rim test initially interpreted --self-test as a repository path and passed with repository arguments. No site or scheduled refresh test.

Next task — replay the frozen candidates on new dated games with full creation and assisted coverage.
