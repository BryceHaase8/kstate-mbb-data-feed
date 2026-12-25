# Collective Portal Site | Roster Tool checkpoint · 2026-12-25
Branch roster-handoff-2028 based on be790fe6d0891c52bdf35e44e7661571946d1b6b. The user reported starting the integration in ChatGPT. Completion, deployment and end-to-end site behavior are unverified. Website packaging remains in the Collective Portal Site project.

## Verified backend
- Next-season player inputs [PR 51](https://github.com/BryceHaase8/kstate-mbb-data-feed/pull/51), [publication](https://github.com/BryceHaase8/kstate-mbb-data-feed/actions/runs/51810588725). See scripts/roster_rc and .github/workflows/roster-2028.yml.
- System Fit V5 [PR 52](https://github.com/BryceHaase8/kstate-mbb-data-feed/pull/52), [publication](https://github.com/BryceHaase8/kstate-mbb-data-feed/actions/runs/51812243615). Numeric parameters in scripts/system_fit/parameters.json replaced a failed secret dependency. Workflow follows Refresh Player Profiles.
- [Verified feed snapshot](https://github.com/BryceHaase8/kstate-mbb-data-feed/tree/6cef25e277b401718d199bc6d8e8ac5d12b7280f). Use the moving skill-grades-feed branch for production. Six public files matched the snapshot. roster-2028.json and impact.json through Dec 23, 5,203 forecast inputs, 365 teams. grades.json, profiles.json, possession.json and system-fit.json through Dec 22, 5,595 Fit records, Synergy through Dec 21. These are historical check values.
- All Fit rows matched the local replay. Checked 300 rotations for arithmetic, ranks, grade bounds, order invariance and missing Fit fallback. Isolated browser adapter passed. Reference patch dry-run only. Historical proxy tests favored the composition benchmark. Predictive accuracy remains under evaluation.

## Contract
Project players to Kansas State for 2027–28. Use 2026–27 opponents, rankings and full schedule as the comparison. Feed projected players into the simulation as well as team ratings. Recalculate identical plans consistently. Separate talent, system fit, skill, lineup coverage and market price. Use athlete:team source IDs and refresh dated data automatically. Preserve saved plans and sharing. No new site deployment from this checkpoint.

## Next task
Audit the new ChatGPT site build against the acceptance checklist in the archived handoff before sign-off, especially simulated player inputs, Fit, nine rotation grades and minutes, scenario swaps, and stale-feed recovery.
