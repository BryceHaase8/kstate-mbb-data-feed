# Website roles v1
2026-12-14 · research-skill-grades-20261212 · 83fcfac

[Display labels](role_labels.json) · [Export](role_export.py) · [Model and limitations](CHECKPOINT_20261214_ROLES_V03.md)

Run python role_export.py PRIVATE_DIRECTORY on roles03.private.json or run the full archetype_v03.py pipeline. Both generate roles_web.private.json with version 1, labels and players keyed by ESPN player ID and team ID joined with a colon. Keep the player export outside Git. Use a season-specific feed and join on both IDs.

Use IDs for filters and the embedded labels for display. For example, a synthetic row could display **PnR Handler · Driver** with **Creator** set to **Primary** and **Guards** set to **Guard / Wing**.

- Look up primary and secondary in labels.offense. PnR Handler uses ball screens. Driver attacks off the catch. Roller and Popper describe the screener. Spot-Up and Movement Shooter distinguish stationary and moving opportunities.
- Look up creation in labels.creation. Null means unavailable or no secondary role. Hide empty fields.
- Map defense and alternate arrays through labels.matchup. Preserve all ties within each array. Empty arrays supply no label.
- Show only true tags via labels.tags. Null means unknown. Frequent screens describes workload.

role_export_test.py verified 5,595 keys, role mappings, ties and tag values against the Dec 12 pilot. Full pipeline and live site were not rerun for this display change. Staff validation remains open.

Next task — stage the generated feed in the website and verify roster joins and labels.

## Connected V8 staging patch, 2026-12-14
research-skill-grades-20261212 at 72bd034, grade-widget a452f87, skill-grades-feed 7e98846, role-refresh b29f58a. This supersedes the private-only delivery step for display IDs and flags. The research export and raw evidence remain private.

Replace V8 root skill-grades.js from [the patch](https://codeload.github.com/BryceHaase8/kstate-mbb-data-feed/zip/refs/heads/grade-widget) and invalidate its cache. Public roles.json contains version, season, through, count and players. Labels ship in the widget. Build the adapter from grade-widget a2a4adc with role_widget.cjs. The panel checks independently every 15 minutes while visible and retries failures after one minute. Each section shows its own source date.

Dec 13 matched ESPN 50c6287 and Synergy 5d7f6e2 with roster 6a37b6f. Verified both anonymous downloads byte for byte, 5,595 joins, grade retention, missing, older, invalid and newer responses in Node. Workflow syntax and publication validator passed locally. Hosted run, deployed browser and staff film agreement remain unverified. PR 36 is open, scheduled for 15:43 and 21:43 UTC after merge. Only later dates advance.

Next task — activate [PR 36](https://github.com/BryceHaase8/kstate-mbb-data-feed/pull/36) after approval and verify its first hosted publication.
