# Defensive Impact development • Dec 23 2026
Branch impact-v4-audit from fb6f148. Offline only. The [five frozen forecasts](IMPACT_OFFENSE.md) retain their original checksum and prospective test. No post-Dec 22 results used.

## Reused development games
Percent reduction in weighted squared scoring error versus equal teammates for 395 games and 53,751 estimated possessions. Larger is better. Each addition fits a ridge correction to combined V4 defensive residuals, holding offense fixed.

| Addition | Dec 9–13 | Dec 14–22 | Pooled |
|---|---:|---:|---:|
| None | .21468 | .22334 | .22031 |
| Role-specific outcomes | .20602 | .21901 | .21446 |
| Historical shrinkage | .22633 | .21590 | .21955 |
| Current box comparison | .22061 | .21331 | .21586 |
| Opposing team alone | .23221 | .22670 | .22863 |
| Within-game opposing rotation alone | .21434 | .22323 | .22012 |
| Other four defenders alone | .23232 | .23007 | .23086 |
| Lineup and team context | .23596 | .23080 | .23260 |
| Roles, history and context | .21665 | .22038 | .21908 |

Context improved defensive-only error reduction from .09207% to .10276%. Its net gain had a paired 3,000 game bootstrap 95% interval of −.00089 to +.02619 percentage points. Repeated teams and exploratory comparisons limit inference. Later-window player defensive correlations moved from .0296 to .0360 for guards, .0225 to .0246 for forwards and .1809 to .1825 for centers. The earlier split alone reached .2157 for centers. Keep the center issue open.

Guard, wing and big assignment counts blend with listed position to weight five overlapping responsibilities. Point, wing, forward, interior and switching weights interact with relevant drive, screen, isolation and post outcomes. Switching is a proxy for assignment diversity. Direct switches, help events and named scorer assignments remain unverified. Historical rates use separate stabilization for steals, blocks, fouls and defensive rebounds. Prior minutes are capped and discounted for changes in minutes per appearance. This is approximate Bayesian shrinkage with heuristic prior strengths.

Context estimates opposing team strength from possession-weighted offensive lineup scores, deviations within that game and the four other defenders' scores. Unknown players contribute zero. These measures reflect coaching decisions and correlated rotations.

## Grade check
Dec 16 grade and Possession Battle snapshots available Dec 18 covered 5,242 of 5,267 IDs. Kept Dec 13 baseline and training games fixed and evaluated only Dec 19–22 (165 games, 22,387 estimated possessions). Later grades have more recent information than the baseline. These results cannot isolate recency from grade construction.

| Addition | Error reduction % |
|---|---:|
| None | .21160 |
| Perimeter defense | .21178 |
| Interior defense | .20660 |
| Rim protection | .21494 |
| Defensive rebounding | .20600 |
| Possession Battle | .20495 |
| All five | .20536 |
| All five plus roles, history and context | .20573 |

Every individual grade interval crossed zero. Possession Battle includes offense and was tested only as an incremental defensive input. No change to standalone grades.

## Reproduction
Use the private fixtures from IMPACT_OFFENSE.md and the Dec 16 grades.json and possession.json pair. Run OPENBLAS_NUM_THREADS=1 python impact_roles.py PRIVATE_FIXTURES PAST_LOGS GRADE_FOLDER. All 13 impact unit tests passed. Independent validation pending.

**Next task** — Score the original five frozen forecasts on the first 400 verified games after Dec 22, retaining combined versus split as primary and the center diagnostic.
