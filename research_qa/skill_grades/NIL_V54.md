# Stock Watch V5.4 evaluation • December 19, 2026

Research only on stock-valuation-pilot from 9e283ea. Run nil_v54.py with data/roster_2027_class_evidence.json and data/roster_2027_advanced.json from c4e5b3b followed by the [V5.3 arguments](NIL_V53.md) in the original order. Pin input prices and features, replacing only the outcome log directory when games through Dec 24 are verified. Compare the Dec 19 issue with games Dec 20–24. Main still ends Dec 18. No independent result yet.

Of 317 eligible provisional players Dec 19, 208 were juniors/seniors, 104 sophomores, four unmatched and one had a previous D-I appearance by ESPN ID across 2023–26. December 12 roster class is descriptive only. The current D-II roster cannot establish prior division for D-I newcomers. No class-based D-II assumption. A confirmed prior-school crosswalk remains missing.

| Spearman rank vs subsequent Game Score per team game | Dec 8–12 | Dec 14–18 |
|---|---:|---:|
| Live, entire sample | .4000 | .4087 |
| V5.3, entire sample | .4187 | .4275 |
| V5.3 holding provisional prices at live | .4156 | .4244 |
| Hold plus constant total | .4154 | .4240 |
| Provisional only, live | .3052 | .3042 |
| Provisional only, V5.3 | .2978 | .2827 |

Reused windows, 4,539 and 3,697 players including 259 and 229 eligible provisionals. Holding reduced overall rank correlation by .0031 both times. Within provisional players the apparent benefit of holding was uncertain, with conditional team bootstrap intervals [−.0213,.0389] and [−.0079,.0571]. Sophomore ranks declined with acceleration in both windows. Junior/senior results were mixed.

Dec 19 across 5,292 matches, V5.3 added $16,357,080 and hold added $10,670,402. The neutral variant preserved live aggregate dollars exactly on all four snapshots. It retained unchanged active estimates for the same group, team, played games and live price, protecting inactive and provisional prices at live. On Dec 19, 3,513 were locked and 386 movable estimates absorbed the remaining adjustment by proportional scaling with largest-remainder rounding. Maximum difference vs hold was 0.769%. Positivity, carry, protected-price and dollar assertions passed, including a synthetic two-step check. Neutrality does not validate contract amounts. Thin update pools can concentrate corrections or make balancing infeasible. No daily publisher integration or website testing.

Next task — score the frozen Dec 19 comparison on independently verified Dec 20–24 outcomes before selecting a release candidate.
