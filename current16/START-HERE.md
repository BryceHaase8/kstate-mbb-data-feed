# Salary Sensitivity 1.6 TEST
Apply to Portal_V8_Roster_Strategy_1_5_3_Recommendations_Workspace.zip, SHA-256 7752be39d27c75940d006373e22a2ea4c70025c9b2c415389abd30ea25ab1938, or its verified successor. Read WEBSITE_CHECKPOINT.md. Do not revert host fixes. Scope is Salary Sensitivity plus separate tournament comparison. Read CONTRACT.md and ACCEPTANCE.md. No deploy.

Add negotiation.js and tournament.js locally as classic scripts after current.js. tournament.json is data only, loaded independently. All V1.5.3 JavaScript, WASM and license included unchanged for reference. Keep existing local paths and any newer website integrations. Never load remote code. All comparisons and staff inputs stay local. No other tabs change.

Run node tests.cjs, node edge.cjs, node verify.cjs, node test.cjs, node opportunity.cjs, node flexibility.cjs and node board.cjs. The original browser tests use Playwright and Chromium from original/, referencing strategy/ in that directory. Public examples are synthetic.
