# Rim Pressure 06 and Finishing 03 • joint review 2026-12-13
research-skill-grades-20261212 • e4a9061dbc18d65e7342276579d41181055ecbd9 • base 428dcf5. Both v0.1 experimental. Same ESPN f83b6961d06270bcdd20068c131fa5a612df60ce and Synergy e4d71d726cb5a88cef166ea96064e8c9bde6547c as [Finishing](CHECKPOINT_20261213_FINISHING_V01.md). From this folder with sibling synergy-data-feed clone named syn:

```sh
node pbp_extract.cjs --self-test
node synergy_extract.cjs --self-test
node finishing_v01_test.cjs
node rim_pressure_v01_test.cjs
node rim_pressure_v01.cjs ../.. ../../../syn
```

4+6+15+15 assertions passed. Repeat aggregate checks matched, including prior Finishing results after adding optional loader callbacks. CLI aggregates only. run(load(root,syn)).players for authorized private analysis.

## Measurement
Pressure forecasts verified rim attempts per 40, combining all roles. Require verified team/game presence, roster ID and team, positive minutes and exact player-game FGM/FGA and 3PM/3PA agreement. 35,793 matched player-games including 3,907 without FGA. Exclusions 6,512 outside verified team-games, 145 unmatched identities/teams, 23 zero minutes and 22 failed checks. 59,780 attempts in 674,746 minutes. Finishing keeps all 59,846 verified attempts because conversion needs no minutes.

Poisson log-link with minutes offset. Center per-40 rates and shrink deviations toward zero. Current rim and FTA volume plus historical DI 2PA and FTA rates (200 prior minutes heuristic). No makes as predictors. FTA is indirect, not a count of rim fouls. Separate rim share and FTA/FGA. Synergy drive count, rim and foul frequencies (4,247 profiles with drives), cut (3,823) and roll (2,555) possessions remain descriptive. No matched Synergy minutes, exclusive outcomes or event linkage established. Role, scheme, competition and teammate creation remain confounders.

Train Nov 12 and earlier predictors against Nov 13–21 outcomes on athlete shards 0–95, reserving 72–95 internally to choose current smoothing before refitting. Test through Nov 21 features against later games on 96–127. Pinned year 2026. Full grades use all matched games. Provisional shooting-style scale from 2,197 training profiles with 50+ early minutes. National midrank separate.

## Diagnostics
1,182 test profiles, 7,171 attempts in 81,119 minutes. Minutes-weighted MAE per 40 pooled 1.822, raw 1.639, stabilized rim 1.488, add history 1.457, add current FTA 1.431. Full bias −0.036. Mean Poisson deviance 1.815 vs 1.899 stabilized and 1.849 with history. Approximate paired 95% intervals for differences [−.148,−.019] and [−.064,−.004] treating athletes as independent. Partial season, shared games, roster selection and role shifts limit inference.

154 test profiles with minutes but zero early rim attempts had +0.745 bias per 40 and MAE 1.847 vs raw zero 1.669. No early minutes (70) MAE 2.183 vs pooled 2.309. No reliable subgroup gain established.

All 5,587 graded. 3,599 with ≥50 matched minutes, 1,445 with fewer positive minutes, 242 historical only, 301 population only. 788 with minutes and zero rim shots. Pressure min/p10/p25/p50/p75/p90/max 14/30/43/55/64/78/100. 197 grades ≥90 including 14 under 50 minutes. Finishing 121 ≥90 including 7 history only. Grade correlation .214 overall, .225 for 2,160 with ≥100 matched minutes and ≥10 matched attempts. At 70+ in this subset, 259 both, 495 pressure alone, 238 finishing alone, 1,168 neither. Selection on attempts limits interpretation. No new shot shards at f369b055c35ff8490a3cebe540d4d8a09e90409f vs ESPN pin. Finishing holdout reused, no independent revalidation.

Next task — validate sparse-evidence calibration for both grades on newly verified future rim games before approval.
