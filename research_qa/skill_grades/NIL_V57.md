# V5.7 role sensitivity • December 20, 2026

Research branch stock-valuation-pilot from de32da1. No production or scheduled validation changes. Run nil_roles.py with the historical log directory. Run nil_v57.py with [V5.6 arguments](NIL_V56.md). The replay reused the seven private prediction panels. A pandas column name collision in the first role check was fixed and all three historical seasons rerun.

## Role persistence

Across seasons ending 2024–26, compare prior year and games through Dec 19 with the remaining season. Require one observed team each season, same athlete ID, and later team games. Missed games count as zeroes. 766 player-seasons with prior MPG ≤10, gain ≥8, current MPG ≥18, 180 minutes, last five appearance average ≥18 with at least three at 18+ qualified. 79.8% maintained at least 18 MPG after Dec 19.

For declines of at least six minutes with six appearances, 75% availability and last five at least four minutes below prior MPG, compare previous top-quartile Game Score with others. Weight cells by smaller group count within season, four-MPG and three-Game-Score bins. Overlap covers 293 proven and 258 other observations. Later minutes 13.55 vs 13.72, Game Score 3.26 vs 2.99, five-minute recoveries 21.3% vs 19.0%. Descriptive only. No contract outcomes.

## Research candidates

Restore uses V5.5 jump proposals on the universal hybrid base. Fast accelerates qualifying breakouts with improved production and two model estimates above live. Use the lower estimate, cap the incremental gap at $500k and shrink by minutes/(minutes+100). Estimates share data. Decline sensitivity starts at five minutes lost with recent evidence. Harsh tests an extra cut for regular, available players with both models below live. Soft attenuates additional reductions as prior production rises above median. Premium variants add only incremental upside or protection to the balanced restore result without redistributing that increment. These are scenarios, not validated market prices.

| Production rank | Dec 8–12 | Dec 14–18 |
|---|---:|---:|
| V5.5 | .4128 | .4213 |
| Hybrid | .4144 | .4216 |
| Restore | .4149 | .4230 |
| Fast | .4150 | .4228 |
| Harsh | .4161 | .4239 |
| Soft | .4141 | .4219 |
| Premium | .4152 | .4231 |
| Premium plus protection | .4151 | .4229 |

In the strong breakout subset (65 and 73), premium vs restore fell from .2664 to .2576 and .1209 to .1026. Team bootstrap intervals for both changes included zero. Extra protection among top-quartile decliners was mixed. Premium plus protection increased Dec 20 total by 0.2325%. Across 21,139 daily pairs it had 209 changes over $100k vs 198 under V5.5. Held and protected prices remained fixed. Reused windows, correlated inputs and selection limit inference. No evidence here of actual willingness to pay.

Next task — evaluate restore and faster breakout variants on unseen games separately from the frozen V5.5 comparison before deciding whether to promote either.
