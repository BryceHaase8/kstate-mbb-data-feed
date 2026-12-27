# Offer Comparison kit 1.1.0

Apply to the existing Roster Strategy Integration Candidate. No valuation changes. Copy strategy/ together into the published static root. Leave the existing strategy.js loader and current GitHub JSON fetch in place. No external solver installation. No test files in the site. Read CONTRACT.md for V1 row fields. This supplement takes priority.

## Smallest integration
Use one classic Worker per solve, posting {rows,opts} to /strategy/worker.js. Terminate on completion, input changes, errors or timeout. Ignore stale responses. Use t from {t} or display {error}. Keep all nine local files together. Netlify _headers should include these lines if the site's MIME mapping needs an override.

    /strategy/highs.wasm
      Content-Type: application/wasm

Check the deployed path returns WASM bytes and no SPA redirect. Allow same-origin workers and WebAssembly execution in applicable CSP. The worker imports the supplied engine and lineup modules itself. Keep the existing site UI if already built. offer.js is an optional reference view. Do not load rotation.js twice into the main window.

Subtract zero-minute and outside commitments once from the solver budget, leaving fixed rotation salaries inside. Never double count a reserve. Filter unavailable candidates before constructing rows. Require an explicit salary or valid quote. Keep the offer player fixed for both solves. Set lock to integer minutes and split to the exact assigned [slot,minutes] pairs. Use only allowed slots in spots. Reject impossible locks. Reuse the result for identical prices. When all positions are already fixed, retain the exact rotation and compare dollars alone, flagging any budget overage. Never edit a saved scenario.

## Optional construction goals
Leave opts.goals absent by default. Offer one optional category and target minutes 0–40 under More options. Multiple keys also work. Example opts.goals = {perimeter:30}. Do not add mandatory floors. Keys in display order are lead, decisions, pressure, three, four, perimeter, rim, possession, efficiency. Pass skills from the existing snapshot.player(id) including position and Efficiency. These are actual modeled five-player coverage minutes. Legacy floors are aggregate player-minutes and independent.

The experimental search starts with maximum impact, then tries at most two guided alternatives. Each gets rescored using the original RotationFit and Efficiency rule. It minimizes total missed target minutes among checked rotations and uses impact to break ties. No guarantee of a global preference optimum. Hard constraints remain in force. Show t.coverage, t.shortfall, t.warning and access to t.unconstrained.picks when present. Missing grades fall back to impact only. If either side lacks coverage, compare both without preferences. Preserve the impact option even when a goal is met. Re-score both rotations using the site's own projection and construction functions, including actual WAB and bid odds. Verify the candidate's lineup rules match the included handoff before exposing goals. No separate team, WAB or NCAA formula.

The original optimizer, offer and worker have local changes in this kit. Keep these files together. Version 1.1.0 includes the V1 valuation adapter and highs-js 1.16.1 plus its LICENSE. See SHA256SUMS for exact builds.
