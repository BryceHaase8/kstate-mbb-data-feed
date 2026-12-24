# Current Impact V4 RC2 site integration prompt

Use the latest Kansas State portal ZIP attached to this message. Integrate the Current Impact V4 RC2 feed for the 2026–27 season (season ID 2027). Keep the visual conventions of the existing site and follow any layout instructions I give separately. Return one complete Netlify-ready ZIP with index.html at its root, plus a concise test summary. Do not deploy or change GitHub.

## Fetch once and join locally

- Public JSON is at https://raw.githubusercontent.com/BryceHaase8/kstate-mbb-data-feed/skill-grades-feed/impact.json
- Reference reader is at https://raw.githubusercontent.com/BryceHaase8/kstate-mbb-data-feed/9f2d8d822b8295c98787abcb2232fc96de7f8859/research_qa/skill_grades/impact_web.cjs
- Include the reader locally as a classic browser script before app.js or implement equivalent checks. No runtime GitHub authentication or server is required. Use the existing site's refresh and error handling. Fetch once per data refresh with cache disabled and deduplicate requests. Avoid a request per player. Allow for temporary lag between facts and Impact refreshes. A late response for an earlier season or date must never overwrite newer data.
- Use the active game log manifest's latestGameDate as the expected through date. The manifest is at https://raw.githubusercontent.com/BryceHaase8/kstate-mbb-data-feed/main/public/portal_game_logs_2027/manifest.json if needed. Call readCurrentImpact(doc, expectedDate) and use the returned lookup with the exact ESPN athlete ID and current ESPN team ID. Preserve zero values. Do not match names.
- Schema 1, model current-v4-rc2, pool active. Each players["athleteId:teamId"] row has nine numbers in order. The first three are offensive, defensive and total Impact. The next three are the corresponding national ranks, then the corresponding 0–100 percentiles. Use the supplied values directly. Do not recalculate ranks within filters or blend the model with V3 again.
- If the download fails, dates disagree, validation fails or the player is missing, preserve the existing V3 total and its existing behavior, indicate fallback discreetly and leave RC2-only fields unavailable. Never show a fabricated zero or retain stale components. Keep previous seasons unchanged.

## Display and scope

Make total Impact the primary number and give users access to both components, ranks and percentiles on the player profile. Support numeric sorting and filtering for all three scores on the player board. Use signed two-decimal values, ranks prefixed with #, and percentiles to one decimal. Higher is better for both components, including defense. Missing values sort last. The national pool includes everyone with positive logged minutes. These estimates are provisional and independent validation is ongoing. Do not add confidence badges.

This change is for Current Impact only. Preserve all other existing features, including skill grades, Possession Battle, traits, archetypes, NIL estimates, Stock Watch, saved boards, roster calculations, budgets and historical data. Do not introduce destination projections or change model inputs for unrelated features.

## Acceptance checks

Verify the network response, exact player matching, signed display, all three sorts, mobile layout, season switching, and a second refresh without another deployment. Test wrong team ID, stale date, corrupt row and network failure. Check that V3 still works when RC2 is absent. Compare actual rendered values to the live JSON. For the Dec 23, 2026 snapshot only, Brock Vice (5175357:2306) has +4.52 total, rank #284 and percentile 94.7, and Brandon Rechsteiner (5103590:2306) has +3.42 total, rank #438 and percentile 91.8. Never hardcode these results. Clearly state any checks you cannot run.
