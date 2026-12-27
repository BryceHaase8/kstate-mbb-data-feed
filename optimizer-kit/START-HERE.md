# Roster Decisions 1.2 • staging
Start from Portal_V8_Roster_Optimizer_1_1_Final.zip. No Netlify deploy. This is an add-on. Keep the site's V1.1 adapter, all financial and projection formulas and manual inputs. The candidate could not be accessed here. Compare the candidate's existing lineup and engine files with V11.md first. If customized, keep the entire kit isolated at /roster12/ and reuse only the host data and projection functions. No changes to existing executable files are needed.

Copy the strategy directory contents together into /roster12/. Load decisions.js then offer-range.js as classic scripts once. Serve highs.wasm as application/wasm. No external solver download. Retain LICENSE. Keep live value-2028.json loading independently. Do not ship docs, tests or a snapshot. Add both containers inside the existing Economics / Offer Comparison section. Keep advanced controls collapsed. No new tabs.

    const config = {
      rows, cap, outside, opts, workerURL:'/roster12/decisions-worker.js',
      project, saveCopy, renderDetails
    }
    const clearRange = mountOfferRange(rangeElement,config,{id,value,target,amounts})
    const clearPlans = mountPlanTests(plansElement,config,{packages,id,national,groups,minImpact})
    // On any scenario, lock, filter, salary, control or feed change
    clearRange()
    clearPlans()

Wire project to the SAME temporary rotation evaluation used by Offer Comparison. Never synthesize WAB. Return plain serializable fields per CONTRACT.md. Keep the active plan unchanged. Reuse host details, grades and coverage via renderDetails. Save only through a new scenario ID. Target is the staff's proposed offer. Value is model.quote(id,split).value. Use 3–5 editable round dollar points around target, no automated ceiling. Prefer the range first. Open plan controls only on request.
 
Reuse the active offer controls for package A and B. In the existing Economics table allow optional Must/Open/Out for returners, salary overrides, surviving commitments, uncertainty and upper price. Do not change board data. Pass all offers in integer dollars. If a player is required in a package, set states[id]='must' as well as offers[id]. A price alone never forces selection. Disable with/without for locked players. Validate selected pools before running. Read CONTRACT.md and ACCEPTANCE.md. Return one complete site ZIP after the smoke test.
