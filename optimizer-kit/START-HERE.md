# Roster Decisions 1.3 • staging only

Use Portal_V8_Roster_Optimizer_1_1_Final.zip as the host. Preserve the functioning V1.1 and valuation loader. This standalone package adds controls and calculations. ChatGPT only needs to wire the host inputs and outputs. No extra navigation or new mathematical model.

Copy strategy/ contents into /roster13/ including the license and WASM. Serve WASM as application/wasm. Load desk.css, decisions.js then desk.js as local classic assets. Other solver dependencies load inside decisions-worker.js. Keep the page's existing strategy.js and its dynamic value-2028.json. No new external executable download. Do not mount offer-range.js or offer.js again.

Inside the existing Economics section mount a single collapsible section using the already normalized Offer Comparison data.

    const dispose = mountRosterDesk(container, {
      model, rows, cap, outside, opts, national,
      workerURL: '/roster13/decisions-worker.js',
      project, renderDetails, saveCopy
    })

Use the published rosterStrategy instance as model. project(picks, costs) must call the actual temporary roster evaluator, returning a plain object with wab, adjem, rank, wins, ncaaOdds (0–100), construction and skills. Never use mock outputs from tests. renderDetails(element, plan) renders the existing coverage and grades from plan.metrics. saveCopy(plan, name) creates a separate scenario via the site's existing new-ID function, including zero-minute commitments and plan.exitCosts once. Supply national for the Market depth button. Do not send staff data to GitHub. Call dispose() on edits outside the component or snapshot changes and rebuild. The desk is a sandbox and does not edit master offers or board data.

The existing website ZIP was unavailable in Codex. Check host field mappings and test one salary pair against the actual depth chart. Confirm changes persist only in newly saved scenarios. Return the integrated ZIP for staff review without deploying.