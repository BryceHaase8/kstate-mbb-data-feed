# December 20, 2026 • Stock Watch coverage review

Research only on stock-valuation-pilot from 40319ba. The approved V5.5 launch code is on main via PR 43. This comparison does not change it or the frozen December holdout.

Run nil_coverage.py with the V5.3 historical logs, stock directory, Dec 18 outcome logs and three snapshot directories from c18863e, 18f2a5a and 8ea0a77. Use nil.json and public/portal_game_logs_2027 in each snapshot. The second reuses the first candidate for unchanged evidence. The last starts independently to simulate launch. Use one OpenMP and BLAS thread.

The upstream model already values active players. V5.5's main adjustment requires an exact opening match to an original V4 ID. Legacy players can qualify separately for the role jump rule, while school-prior freshmen can qualify for the accelerated rule. Ranked freshmen, provisional players and held prices generally carry forward. A zero adjustment therefore need not imply a fresh V5.5 estimate.

For active unmatched players untouched by V5.5, apply the stable-fold V4 predictor with the same team/schedule, box, prior-season, shrinkage and dollar limits. Balance separately within source and minute bands. Expanded includes legacy and freshman sources. Broad adds provisional. Other anchors and existing changes remain intact. This estimates incremental coverage, without simulating production carry of the added adjustments. A group can stay flat if its adjustment pool is too small. A nominal one-dollar change is not a validity test.

The V4 model was trained on a selected label population. Cross-group extrapolation may be biased. Both replay windows were seen during model development. No transaction labels. A new release would need tests of repeated daily behavior, provenance guards, discontinuities at eligibility thresholds and treatment of the publisher floor.

Of 4,729 active updates on Dec 20, 2,571 received V5.5 changes, including 19 of 626 legacy players. Expanded changed 3,960 and broad changed 4,581. Aggregate totals held and all prices cleared $20k. An initial preview mistakenly carried Dec 13 state into the launch simulation. Resetting it reproduced the actual V5.5 first-launch preview for all 5,305 matched IDs.

| Subsequent Game Score ranks | Dec 8–12 | Dec 14–18 |
|---|---:|---:|
| V5.5 | .41275 | .42129 |
| Expanded | .41259 | .42167 |
| Broad | .41293 | .42204 |

Paired school resampling intervals for overall gains included zero in both periods. Legacy production ranks rose .41085→.41343 and .37880→.38502. Ranked freshmen rose .27077→.28030 and .34243→.35154. Broad provisional minutes ranks fell .62309→.60471 and .65698→.63421. Retain the approved launch pending stronger evidence. Kansas State totals were $8,834,796 upstream, $8,877,995 V5.5, $8,592,101 expanded and $8,594,384 broad.

Next task — replay the expanded rule across consecutive daily updates, checking small samples and cap frequency before considering any production change.
