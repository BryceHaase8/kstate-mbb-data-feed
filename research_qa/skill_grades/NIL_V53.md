# Stock Watch V5.3 • December 19, 2026

Branch stock-valuation-pilot from b00f296. Offline only. Run nil_v53.py with the [V5.2 replay inputs](NIL_REPLAY.md) in the same order, including the frozen freshman method file from public/stock_watch. No player exports or live changes.

## Who qualifies

Start with V5.2 where available and otherwise use live prices. Include unique ESPN IDs with played games and prices. Active updates require a positive currentOnly, six appearances, 100 minutes, 12 minutes per team game and 12+ minutes in three of the last five appearances.

- Unranked means the frozen UNRANKED_SCHOOL_PRIOR_2026 method with a freshman anchor. Missing rankings can include unmatched players.
- Provisional means the $50,000 site fallback without matched prior-season D-I history. This mixed group cannot identify all D-II transfers or establish D-II-specific accuracy.
- Role jump requires a historical or legacy anchor, at most ten minutes per team game last year and an increase of eight or more. No individual overrides.

Fast moves toward the existing current-season estimate with a clipped log difference and minute shrinkage. Selective keeps that freshman rule. For the other two groups only positive adjustments apply, phased in from 15 to 25 minutes using the lower of season minutes per team game and last five appearance minutes. These exploratory rules replace V5.2 adjustment limits for qualifying cases. Neither version forces total dollars to remain flat.

Carry the previous candidate across identical played-game ID sets, school and unchanged live price when both snapshots are active. This held 4,037 prices steady Dec 18→19. Without that check the fast calculation differed from the prior carried estimate by up to $123,807. Carry changed the fast total by −$616,645. This does not suppress underlying live changes or handle corrected stats separately. Snapshot gaps exceed one day earlier in the replay.

## Results

Spearman ranks against Game Score per team game, Dec 8–12 and Dec 14–18. Same previously studied windows with different live releases, overlapping players and no verified contract labels. The expanded sample includes players outside V4. Compare each version within the same row. Full reliance on currentOnly ranked eligible players .237 and .247 vs .251 and .251 for the starting model.

| Cohort | n | Live | Starting | Fast | Selective |
|---|---|---|---|---|---|
| All | 4539 / 3697 | .400 / .409 | .404 / .412 | .419 / .427 | .419 / .428 |
| Eligible | 713 / 689 | .247 / .250 | .251 / .251 | .270 / .265 | .272 / .274 |
| Jump | 276 / 315 | .205 / .248 | .212 / .255 | .228 / .255 | .224 / .268 |
| Provisional | 259 / 229 | .305 / .304 | .305 / .304 | .292 / .264 | .298 / .283 |
| Unranked | 178 / 145 | .249 / .230 | .249 / .230 | .281 / .249 | .281 / .249 |

Selective eligible minutes ranks increased from .241/.257 to .277/.304. Conditional school bootstrap 95% intervals for eligible production gain were [−.0007,.0422] and [.0037,.0411]. Provisional minutes improved but production fell in both samples. Keep that group in research. Dec 19 selective total increased $16,357,080 (0.761%) across 5,292 matches vs live. No publication. Outcomes end Dec 18.

Next task — test selective updates with provisional players held at baseline against the full selective version on fresh Dec 20–24 outcomes using the Dec 19 snapshot.
