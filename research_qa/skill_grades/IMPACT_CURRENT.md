# Current Impact V4 RC1 • Dec 24 2026
Branch impact-v4-audit from 19689f1. Current only. Private candidate, no live or scheduler changes. Follow [staging inputs](IMPACT_STAGE.md). Use the same command with --current replacing --review. Run node impact_current.cjs EXPORT/impact-current.json for QA. No projected scores or confidence labels. Keys use athlete:team, each value is offense, defense and their displayed sum. Reader requires matching date and model. Retain V3 in production.

## Selected formula
Start with scaled context and estimate separate leave-one-out peer means for offense and defense, downweighting players exponentially with absolute distance in minutes (40-minute scale, minimum denominator one). Preserve the first point of deviation. For the remainder use a Bayesian-style weight m²/(m² + 120²) on the estimate and the balance on the peer mean. Center each side on the national minute-weighted mean. The weight is heuristic. Peers reflect playing time and therefore coach selection. Very low minutes can still imply a below-average estimate even without useful performance evidence.

## Evidence
Run python impact_current.py audit PRIVATE_FIXTURES PAST_LOGS using the original archived lineup fixtures. The previous two development windows (395 games) yielded 0.25690% weighted squared error reduction before versus 0.26316% after, relative to equal teammates. The paired game bootstrap 95% interval for improvement was −0.02308 to +0.03453 percentage points. Changing only under-100 and 100–199 groups helped slightly, changing only 200+ hurt slightly. Full shrinkage toward discounted qualified history lost accuracy. Choose the one-point band for tail control over a two-point band with nearly identical pooled accuracy. Reused dates, fitted scale and candidate selection preclude an independent gain claim. The original frozen 400-game test concerns earlier models and cannot certify RC1.

Dec 23 replay matched all 14 K-State roster IDs and 5,334 national active rows. Among 1,867 players under 100 minutes, absolute displayed scores of five or more fell from 115 to 10. Among 2,443 with 200+ minutes the median was −0.06 and 90th and 99th percentiles +4.74 and +9.06. National offensive range −7.43 to +8.72, defensive −5.60 to +9.81. High-end defensive magnitudes and low-minute centers warrant film review. Prior V3 contributes to both components. These are provisional estimates, not measured points saved.

33 tests passed. Current build and reader executed on pinned staging files. Shell wrapper syntax checked. Original forecast hash unchanged.

**Next task** — Review the K-State component rankings against staff film observations before any release decision.
