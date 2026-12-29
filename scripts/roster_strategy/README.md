# Roster Value V1 · Dec 27 2026 · roster-value-v1

Daily numeric model and reusable optimizer. No staff plans, offers or player names are published. Build from stock-v6, roster-2028, profiles, fit and impact plus the daily roster and logs. The fit and impact joins check coverage. No new Fit or retention multiplier. Held quotes and missing eligibility or projections are excluded. Source dates are independent, with matching game cutoffs required for roster, impact and prices. Failure leaves the last valid feed in place.

## Website contract

Copy strategy.js into the site once. Load it as a classic script. Fetch JSON on page load and daily refresh with cache revalidation from

https://raw.githubusercontent.com/BryceHaase8/kstate-mbb-data-feed/skill-grades-feed/strategy/value-2028.json

Use the existing proxy if needed. Check schema, season and through against the matching roster snapshot. Keep the last compatible combination on errors and show dates. Never load remote executable code dynamically.

    const model = rosterStrategy(feed, budgetDollars, 'base')
    const standalone = model.quote(playerTeamId)
    const role = model.quote(playerTeamId, [[1, 12], [2, 4]], plannedDollars)

Keys are athleteID:teamID for the source school. Slots 1–5, amounts integer USD. Levels none/conservative/moderate/base/elevated/aggressive. Recreate on budget, level or data change. Returns current, market, impact, value, share (fraction), gap (value minus market), vsPlan (value minus spend). Null quote means uncovered. Null value means unavailable. When model.available is false show the minimum budget warning, preserve market and manual prices. Use full budget for value. The feed carries the development reserve. Never double subtract it.

Market curves are planning assumptions by tier and price. Position affects replacement cost and impact. Role premiums were stress tests only. Changing price scenarios, replacement statistics, reserve, impact or target in this contract flows through JSON. Productivity is linear in minutes. This is budget allocation under a 0 WAB objective, not observed contract evidence.

## Optional comparison

Vendor offer.js, worker.js, engine.js, highs.js, highs.wasm and LICENSE together (highs-js 1.16.1). Serve WASM locally. Call attachOffer(root,{fixed,pool,model,opts,forecast:offerForecast(project),workerURL}) and invoke returned cleanup whenever scenario inputs change. project(picks) must use the existing isolated site calculator returning projectedWab and ncaaOdds on 0–100 scale. A pick has m and split. Validate against actual site before enabling. No writes to saved plans.

Supply unique eligible rows with id, name, impact from quote, cost, spots (allowed slots), years, skills (Decisions, Shooting, Possession). Fixed players use positive integer lock minutes and optional split. Exclude zero-minute commitments from optimization and account for their costs once. Pool max defaults to 32, minimum 8. opts contains count (total rotation size), budget net of outside costs, optional floors (qualifying player minutes), carry (minutes with two years remaining). Keep locked costs inside budget. Enforce identical constraints for both prices. Each position needs 40 minutes. Infeasibility is not zero odds. The linear objective is team impact. Fixed splits that cannot fit should be corrected explicitly.

## Validation

Run build.cjs with source directory and output filename, then verify.cjs with that filename on Node 24. Local six-scenario and solver checks passed. Hosted checks recorded by Roster value 2028. Actual site wiring untested. Next task is to verify the website adapter against this feed in staging.

## Dec 29 — synchronization repair candidate
Roster Value was through Dec 28 but still referenced Dec 22 Profiles/Fit after both published Dec 28. Explicit dispatch after successful System Fit and Stock Watch publication complements existing Roster 2028 and scheduled triggers. Expected cutoff mismatches defer publication until a later trigger; lagged Profiles/Fit remain allowed if aligned to each other, not ahead of facts. Pin SHA-256 of all five analytical input files and reject publication if any changed or any of the four dates regresses. Pin artifact is not published to the consumer feed. Serialized production runs; no math or browser contract changes. Eight input-guard regression tests run on pull requests; hosted publication/dispatch verification pending.
