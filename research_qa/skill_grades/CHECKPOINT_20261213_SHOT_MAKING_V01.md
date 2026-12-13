# 05 Shot Making v0.1 • 2026-12-13
Experimental DI research, branch research-skill-grades-20261212, implementation 9731beb, base 2536a71. Pinned ESPN f83b6961d06270bcdd20068c131fa5a612df60ce including raw events and Synergy e4d71d726cb5a88cef166ea96064e8c9bde6547c. From here with sibling synergy-data-feed clone named syn:

```sh
for f in shot_making_v01_test midrange_v02_test midrange_v01_test rim_v02_test rim_pressure_v01_test finishing_v01_test pbp_extract synergy_extract; do node "$f.cjs" --self-test || exit 1; done
node shot_making_v01.cjs ../.. ../../../syn
```

26 new + 89 regression assertions passed. Aggregate repeat matched. Private fitNational(people) artifact includes Maps (use Node v8 serialization). Reload and score(people,fitted) with recomputed expectations reproduced all player results. Pinned research CLI only, no feed changes.

## Definition
Field points minus expected field points at actual shot value, expressed per 100 verified FGA. Stabilize with prior-season DI FT and three-point accuracy. Keep observed and projected excess, opportunity, evidence, grade and national percentile separate. No FT points, shot-choice penalty or additive stacking with existing grades.

128 shards, 1,682 games, 196,271 attempts. First two days (Nov 1–2, 13,905 shots) establish benchmarks only. 182,366 scored. Match raw events by game, shooter, team, shot value and coordinates, require agreement on type and multiplicity. 2,827 ambiguous/unmatched attempts across snapshot. No outcome or assist ID in link key. Use six zones, distance bands, zone-centered shot-type differences and opponent residuals with provisional smoothing. Unknown type falls back to location. No verified possession clock, transition, assist-attempt attribution or event-linked contests. Four marginal Synergy contest views (3,448 profiles) descriptive only. SSQ/SSM excluded. Context proxies can encode scorer labeling, scheme and shot mix.

## Identification and tests
Four folds by ESPN athlete ID modulo 128 grouped in 32 shards. Each national player scored with models excluding their entire fold. Peer-only difficulty tables update after each date through Nov 21, then freeze. Training players also excluded from their own peer benchmarks. Select difficulty by Nov 13–21 Brier and tune shrinkage and historical prior by attempts-weighted squared error forecasting that window from Nov 3–12. Test Nov 3–21 player estimates on later games. Common national grade anchors use 1,179 out-of-fold early forecasts with ≥30 scored FGA. Validation bands use fold-specific training references. No new independent season.

Primary held-out fold 96–127 (1,081 players, 23,463 shots) Brier zone .231091, distance .230535, type .227043, opponent .227021. Difference vs zone approximate 95% interval [−.004945,−.003195]. Opponent increment tiny. Brier tests context given observed shot type. Player prediction tests future points above those expectations separately.

All four folds (includes primary), 4,250 players, 92,563 later FGA. Early bands 0–39 / 40–59 / 60–79 / 80–100 later excess −3.79 / −0.80 / +5.94 / +8.22 per 100. Group sizes 1,122 / 2,185 / 693 / 250. Predicted −4.92 / −0.30 / +3.71 / +9.04. Attempt-weighted player RMSE raw 36.94, neutral 26.05, stabilized direct 25.91, history 25.89, combined 25.75. Paired MSE difference vs history [−.001189,−.000197] in points-per-shot squared, but primary interval crosses zero. Approximate player-clustered intervals ignore shared training and games. Small incremental gain, large individual error.

5,587 graded, 4,690 direct, 335 history only, 562 population only. 2,427 with ≥30 scored FGA. Min/p10/p25/p50/p75/p90/max 0/28/39/49/56/72/99. Zero estimated excess maps to 50. 149 graded ≥90, four below 30 attempts including two history-only. Display evidence flags. Hold production for independent calibration, evidence review and frozen reference.

Next task — review Shot Making calibration, particularly indirect-only highs and sensitivity to event labels, before research approval.
