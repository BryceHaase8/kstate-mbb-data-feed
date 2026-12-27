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

## V1.2 overrides
RosterDecisions.session(config) takes a frozen snapshot per view. cap is full dollars. outside is fixed money outside this optimization including nonrotation salaries once. No implicit reserve. opts carries count (default 10 total), floors, carry and optional V11 goals. Do not pass budget or bonus. rows covers the deduplicated eligible pool including returners. Provide required V1 fields and skills. Explicit lock and split remain binding. Additional fields:

* returner boolean, status must/open/out (open by default). Must means selected, minutes can float without lock. Out cannot re-enter. Keep locked minutes only on fixed players. For a contingent 18-minute role, allow it to float when open or use two separate sessions to explicitly release the lock. Do not compare fixed vs floating roles without disclosure.
* exit is dollars owed only when unselected. Full cost when selected includes all guaranteed money. Keep excluded returners with exit in rows. Outside may not also contain exit. Never drop zero-minute commitments.
* eligible and available false exclude a row. uncertain true removes an optional player in the miss test. low/high absolute dollar overrides apply only to unlocked, nonmanual prices and otherwise fall back to cost. Validate low ≤ cost ≤ high. No probability implied. Pre-filter unknown eligibility, invalid money and duplicate IDs. Supply price provenance in host.
* project(picks,{total,committed}) returns {wab,adjem,rank,wins,ncaaOdds,construction,skills} using unrounded website outputs, odds in percentage points. Each pick includes m, split and cost. renderDetails(element,result) draws host construction and skills. saveCopy(result,name) must create a new ID preserving outside commitments, exitCosts and source settings. The host retains nonrotation roster identities.

Methods return promises except supply and close. Run serially, cancel via close() and remount on changes. Each session reuses one worker and caches identical inputs. plan({name,offers,states,miss,price}) uses id-keyed offers and states, array of missed IDs, price cost/low/high. batch(list) compares packages sequentially. Results contain metrics, picks, retained, departed, committed, total, left or error. Never treat a timeout as infeasibility.
range(id,amounts,target,value) requires the player at each point. Use a lock for fixed role. Highest tested salary with WAB ≥0 is conditional and discrete. Show actual changes between tested points. A new roster is not evidence of an exact price threshold.
retention(3) seeks distinct groups using the exclusions below. stress() reoptimizes four market conditions. These are flexible alternatives, not guaranteed robustness of one locked plan.
supply(national,groups,minImpact) computes eligible unique counts, median quoted cost and first-to-third impact difference. Supply comparable national and board rows, consistent price level and normalized IDs. groups maps labels to host predicates for positions, existing archetypes and skill combinations. This is descriptive depth, not expected portal entry.
marginal(id) compares required vs excluded using the same pool and reports with-minus-without WAB and spending. Display replacements and actual minutes. Experimental, no new dollar valuation.

## 1.3 supersedes the V1.2 retention search
Supply a single snapshot of eligible players in rows. Include returners marked out if a release commitment is owed. Do not pass a role as a lock unless the minutes are fixed. For flexible returners use lock 0, returner true, max and allowed spots. For fixed returners pass integer lock and exact split. Hard locks always take precedence. Choose the lowest plausible minutes and role assumptions with staff before interpreting results. Current engine uses 8–32 minutes for optional rotation players unless max is supplied. A player who must stay but never plays belongs in outside commitments.

The optimizer now excludes each already returned keep/drop combination. For each prior retained set S, require sum(1−selected) across S plus sum(selected) across other eligible returners to be at least one. Only returner decisions count. Search stops at the requested count, infeasibility or solver error. With optional coverage preferences active the search remains heuristic. Plans are alternatives, not calibrated probabilities.

Range results also expose unchangedRosterLimit per solve (salary plus unspent cash), and affordableWithKnownRotation across successful 0 WAB rotations. This cash-only bound assumes every other contract stays unchanged. The headline displays the highest tested qualifying salary and never extrapolates WAB. Blank means no qualifying tested point. An unsupported projection is an error. No changes to V1 financial valuation.

The desk creates A/B packages, tests four availability cases, sorts supply by board count, and compares with/without WAB and cash. The latter three are exploratory. No new objective, probability estimate or price calibration. Configure the optional high prices and uncertain flags first. If no uncertainties are entered, stress results may coincide. Availability cases reoptimize; they do not prove a fixed roster is robust. Market depth uses the provided national universe and the actual filtered candidate pool. Pass archetype labels on rows and the full skills object. Show age of inputs. Small samples and contingent acquisitions warrant judgment.
