# Stock Watch V5.1 • December 19, 2026

Research branch stock-valuation-pilot, building on 81eba87. Run nil_v51.py with the four input directories and single-thread settings from [the pilot](NIL_PILOT.md). No published price, UI or refresh changes.

## Transfers

ESPN history from e5a1de3. Fit 1,234 transfers from 2023→24 and 2024→25 after excluding test athletes. Test 956 moves from 2025→26. Require one observed team each season, 300 source minutes, at least one destination appearance and a known destination in the source year. Exact team labels and athlete IDs can miss renamed teams or unlinked players. Minutes indicate playing opportunity. They cannot establish willingness to pay.

A step up means the destination's prior-season schedule-adjusted scoring margin exceeded the source's by at least five points per game. Team ratings use capped margins and four games of shrinkage. Matchup features use minutes-weighted opponent points scored and allowed from other paired games, shrunk by five games, plus share of minutes and Game Score lift against opponents with a shrunk margin of at least five. Lift shrinks toward zero with 160 minutes. These proxies include pace and do not identify individual defenders.

| Inputs | All Game Score MAE | Step-up MAE | Step-up minutes MAE |
|---|---:|---:|---:|
| Box | 3.038 | 2.968 | 8.21 |
| + source strength | 3.024 | 2.884 | 7.96 |
| + schedule | 2.966 | 2.829 | 8.00 |
| + destination and gap | 2.939 | 2.767 | 7.89 |
| + matchup detail | 2.921 | 2.777 | 7.79 |

Across 300 step-ups median minutes per team game fell from 25.59 to 18.73 and median Game Score from 7.20 to 4.56. The all-transfer matchup change has a source-team bootstrap 95% interval of −0.063 to +0.022 Game Score. Use destination context only for a specified landing spot.

Among 221 step-ups with 300+ minutes on both sides, per-40 rank correlations were .838 for three-point attempts, .819 offensive rebounds, .813 assists, .781 blocks, .701 defensive rebounds, .633 free throw attempts, .545 field goal attempts, .535 steals and .418 turnovers. Stabilized true shooting was .296. These are conditional associations across positions, partly reflecting role persistence.

## Historical V4 estimates

Hold schools out in five folds for 2,972 players. December 12 box stats alone ranked .708 against V4. Adding team strength reached .799 and schedule .807. With previous season features, matchup detail raised rank correlation from .822 to .826 while mean absolute dollar error rose from $196,697 to $197,729. V4 is a model benchmark. Verified deal accuracy remains unknown.

## Price test

Freeze December 12 inputs before selecting future games. Exclude each held athlete's V4 label from fitting. Blend clipped log differences from Stock Watch with minute shrinkage, centering shifts by bisection to preserve total dollars separately below 10, 10–19.99 and 20+ minutes per team game. All three totals passed within relative tolerance 1e-10. Of 2,474 priced returners 2,335 were eligible for changes. Other prices stayed fixed.

Spearman correlation with future Game Score per team game, including zeroes for missed games. One snapshot, two blocks with overlapping athletes. Exclude publication day.

| December | Players | V4 | Stock | Balanced | Balanced with matchup |
|---|---:|---:|---:|---:|---:|
| 14–15 | 715 | .319 | .372 | .389 | .390 |
| 16–18 | 1,269 | .344 | .410 | .423 | .424 |
| 14–18 | 1,711 | .333 | .398 | .412 | .413 |

Conditional 95% team bootstrap on fixed ranks for detailed vs Stock was +.0113 to +.0193. Increment for detail alone was −.0009 to +.0021. Balanced vs Stock rose .382→.388 for bigs, .399→.415 forwards, .405→.419 guards and .386→.408 wings. Below $100k opening it rose .359→.392, $100k–499k .264→.292 and $500k+ .276→.291. Below ten minutes opening still led .122 vs .106 balanced. Total preservation allows median movement, including $360,704→$383,376 for regulars in the detailed evaluation sample.

Separate exploratory school-fold regression on this same outcome window gave Game Score MAE 3.885 for price plus box, prior and team/schedule inputs, 3.911 adding matchup detail, 3.904 adding four targeted action features on top and 3.900 using all 30 Synergy rates instead of those four. This uses contemporary outcomes from other schools for fitting. No historical Synergy transfer test. No new post-Dec 18 holdout available. Retain the simpler balanced version for research only.

Next task — replay the frozen balanced model on fresh weekly snapshots after December 18, comparing a frozen opening price below ten minutes against the regular blend.
