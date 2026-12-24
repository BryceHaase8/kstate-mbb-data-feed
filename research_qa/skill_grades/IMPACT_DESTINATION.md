# Destination projections • Dec 24 2026
Offline on impact-v4-audit from 8ebf726. Follow the [role model](IMPACT_TRANSFER.md) seasons and cohorts. The 2026 destination season was excluded from training but previously reviewed. December and full inputs predict the same outcomes. Players with no logged appearance are excluded.

## Competition
Source-year incumbents are the only historically observable rotation used here. Compare standardized assists, perimeter attempts, rebounds and blocks to weight incumbent minutes and shot volume by role similarity. Include minute concentration. These are role proxies. Historical commitments, actual positional vacancies and future personnel were unavailable. No future team minutes enter the features.

Full minutes RMSE changed from 8.844 to 8.826 and December from 8.934 to 8.938. Leave these additions out of scoring. The separate staff_projection function accepts planned minutes by ID, rejects impossible allocations, reports overlapping workload and limits one candidate to the smaller of 40 and remaining minutes. Its weighted estimate is allocated minutes divided by 40 times projected total. It does not optimize multiple additions or infer departures.

## High-major calibration
Train the earlier role model on the 2024 class and partially pool its 2025 move-up residuals toward zero. Apply the correction to the refitted 2024–25 model for 2026 move-ups only. Positive bias means overprediction. Units are per destination team game.

| Move-up sample | Minutes bias before / after | Minutes RMSE before / after | Points bias before / after |
|---|---:|---:|---:|
| Full 207 | +1.68 / −0.37 | 8.71 / 8.55 | +0.69 / −0.47 |
| December 205 | +1.50 / +0.07 | 9.03 / 8.91 | +0.57 / −0.38 |

Paired destination bootstrap with 2,000 draws gave 95% intervals for minutes RMSE changes of −0.42 to +0.11 and −0.32 to +0.06. Keep correction experimental. Staff scenarios use the unadjusted role model.

## Projected Impact prototype
Fit adjusted offensive and defensive team ratings on minute-weighted sums of stabilized player box rates from 2023–25. Allocate the centered linear terms to players, then forecast these two destination values from source role and program features. Total is their sum. This estimates box production associated with team ratings. It does not identify individual causal effects, recreate V4 or validate an absolute point scale.

| Role inputs | Destination box correlation O / D / total | Qualified historical V3 correlation | Move-up V3 correlation |
|---|---:|---:|---:|
| Full | .608 / .678 / .716 | .414 (807) | .421 (120) |
| December | .578 / .631 / .677 | .380 (801) | .358 (120) |

Among 91 move-ups with multiple qualified transfers at the same destination, subtracting each destination's transfer mean lowers correlations to .328 and .277. V3 shares box inputs and selects qualified players. No verified historical V4 panel. Treat these as diagnostics.

## Replay
Run python impact_destination.py PAST_LOGS CURRENT_LOGS TEAM_CONTEXT PRIVATE_FIXTURES/prior.json with the Dec 22 archive. All 29 impact tests passed. Synthetic K-State capacity checks used the six largest current workloads as an example only. All 5,320 outside players produced finite component sums within the scenario minutes budget when considered separately. No live changes. Original independent test pending.

**Next task** — Compare the archived destination forecasts with later opponent-adjusted lineup results for transfers, using the same-program comparison and reporting move-ups separately.
