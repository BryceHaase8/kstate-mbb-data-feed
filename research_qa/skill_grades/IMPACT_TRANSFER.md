# Transfer role forecasts • Dec 23 2026
Offline on impact-v4-audit from cd106e4. [Prior check](IMPACT_PORTABILITY.md). No production or frozen forecast changes.

## One-season holdout
Train on players changing D-I teams into seasons ending 2024 and 2025. Hold out all destinations ending 2026. Player identity links consecutive seasons. Require positive logged minutes on both teams, so forecasts are conditional on playing. Team changes proxy transfers. Exclude incomplete source features including missing destination ratings. Full histories retained 2,089 training transfers and 1,361 of 1,374 test transfers across 341 programs. Separate December 22 replays used 2,063 training and 1,345 of 1,361 test transfers. These are two views of the same outcome season. Historical logs include retrospective corrections.

All features use only the source season up to cutoff, including opponent-adjusted team ratings for both schools. Baseline uses minutes and points per appearance. Team adds program strength. Role adds starts, participation, volume, stabilized per-40 rates, offensive workload and minutes-weighted schedule. Only the destination identity comes from the target season. Use source-year ACC, Big Ten, Big 12, Big East and SEC membership for move-up checks. No historical as-of Synergy, archetype or comparable V4 grade panels verified across these classes.

## RMSE per destination team game
Shots are FGA + 0.44 FTA. Production is Hollinger Game Score, a box measure distinct from net impact. Include missed games in denominators. Lower is better.

| Inputs | Minutes | Points | Shots | Production |
|---|---:|---:|---:|---:|
| Full baseline | 9.450 | 4.765 | 4.094 | 3.684 |
| Full team | 8.971 | 4.527 | 3.873 | 3.514 |
| Full role | 8.844 | 4.461 | 3.793 | 3.423 |
| December baseline | 9.409 | 4.776 | 4.101 | 3.692 |
| December team | 9.023 | 4.588 | 3.929 | 3.556 |
| December role | 8.934 | 4.536 | 3.859 | 3.492 |

Paired destination bootstrap, 2,000 draws. Full role minus team 95% intervals for minutes and scoring were −0.214 to −0.035 and −0.104 to −0.024. Full move-ups (207) improved from 8.997 to 8.709 minutes and 4.437 to 4.286 points, but role overpredicted by 1.68 minutes and 0.69 points. December move-ups (205) overpredicted by 1.50 minutes and 0.57 points. Only shot volume clearly improved over team in that smaller December group. Full-source players under 10 MPG (288) showed uncertain gains.

## Readiness
Run python impact_transfer.py PAST_LOGS CURRENT_LOGS TEAM_CONTEXT 'Kansas State Wildcats' using the team replay fixtures and archived data through Dec 22. Full and cached validation results matched. All 26 Impact tests passed. The project function refits on all three December classes for an offline Kansas State scenario. All 5,320 active players outside K-State received finite estimates. For 130 without a rated opponent, use their team's schedule and mark internally. This fallback has coverage testing only. Recompute from current game logs, never from future destination minutes. No live job or publication. Inputs do not include roster vacancies or individual competition for minutes. This is a December scenario, not a validated year-round refresh or a points-per-100 metric.

**Next task** — Test a destination playing-time model using returning-player workload known at the projection date, with separate calibration checks for high-major move-ups.
