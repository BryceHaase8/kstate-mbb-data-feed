# Collective Portal Site | Roster Tool checkpoint · 2026-12-25
Branch roster-handoff-2028 based on be790fe6d0891c52bdf35e44e7661571946d1b6b. The user reported starting the integration in ChatGPT. Completion, deployment and end-to-end site behavior are unverified. Website packaging remains in the Collective Portal Site project.

## Verified backend
- Next-season player inputs [PR 51](https://github.com/BryceHaase8/kstate-mbb-data-feed/pull/51), [publication](https://github.com/BryceHaase8/kstate-mbb-data-feed/actions/runs/51810588725). See scripts/roster_rc and .github/workflows/roster-2028.yml.
- System Fit V5 [PR 52](https://github.com/BryceHaase8/kstate-mbb-data-feed/pull/52), [publication](https://github.com/BryceHaase8/kstate-mbb-data-feed/actions/runs/51812243615). Numeric parameters in scripts/system_fit/parameters.json replaced a failed secret dependency. Workflow follows Refresh Player Profiles.
- [Verified feed snapshot](https://github.com/BryceHaase8/kstate-mbb-data-feed/tree/6cef25e277b401718d199bc6d8e8ac5d12b7280f). Use the moving skill-grades-feed branch for production. Six public files matched the snapshot. roster-2028.json and impact.json through Dec 23, 5,203 forecast inputs, 365 teams. grades.json, profiles.json, possession.json and system-fit.json through Dec 22, 5,595 Fit records, Synergy through Dec 21. These are historical check values.
- All Fit rows matched the local replay. Checked 300 rotations for arithmetic, ranks, grade bounds, order invariance and missing Fit fallback. Isolated browser adapter passed. Reference patch dry-run only. Historical proxy tests favored the composition benchmark. Predictive accuracy remains under evaluation.

## Contract
Project players to Kansas State for 2027–28. Use 2026–27 opponents, rankings and full schedule as the comparison. Feed projected players into the simulation as well as team ratings. Recalculate identical plans consistently. Separate talent, system fit, skill, lineup coverage and market price. Use athlete:team source IDs and refresh dated data automatically. Preserve saved plans and sharing. No new site deployment from this checkpoint.

## Integration update · Dec 25
First Roster Tool website pass requires revision. Specific defects pending review. No acceptance or deployment confirmed. Keep latest trusted site changes. Do not revert to the earlier reference build.

[Stock Watch repair #53](https://github.com/BryceHaase8/kstate-mbb-data-feed/pull/53) merged. [Publication](https://github.com/BryceHaase8/kstate-mbb-data-feed/actions/runs/51816115121) verified. Use skill-grades-feed/stock-v6.json for prices and recalculated history. Original archive preserved. Dec 25 snapshot e65c31a4a63a764abce727c45f1b1bcc1d0e8e77 matched local output across 6,138 prices and 54 dates. Savkov 5462456 opened at $400,000 and recalculated to $1,046,809. Never apply the legacy international multiplier again.

Website action pending. Apply Stock-Watch-Repair.zip to the revised site in ChatGPT. Verify player profiles, Stock Watch, Board, exports and Roster Tool use matching prices. Preserve custom costs. Patch syntax and isolated feed checks passed. Full website tests remain pending. Combine both changes into one Netlify upload after review. Daily feed updates should then refresh automatically.
Repair ZIP SHA256 b182c014909505689ceafaa1dc75d38d61f2000f90f32e8e58e94404974cd0ed

## Next task
Review the first Roster Tool implementation with the user and identify specific corrections before final integration.
