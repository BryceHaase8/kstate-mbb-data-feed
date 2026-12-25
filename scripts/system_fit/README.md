# System Fit V5 staging
Dec 25 2026 · system-fit-staging from 35cca1b9. The owner approved publishing the numeric model weights in parameters.json. The workflow follows Refresh Player Profiles. Only numeric results go to skill-grades-feed. Use readFit with a matching grades snapshot, keyed by athlete:team. Hide Fit when unmatched. Efficiency is a scouting grade.

Local tests covered December 17 and 22 inputs, 5595 players each, exact preview parity on original inputs, six one-point changes after latest facts, no Kansas State changes, stale and mismatched date rejection, corrupt row rejection. YAML parsed. Hosted workflow and website integration untested. No change to projections. Pregame minutes proxy across 212 games reduced attempt margin MAE from 10.352 to 9.979 with mean Possession Battle, but bootstrap interval for change included zero. Point margin error rose from 18.953 to 19.007.

The first hosted test failed because the secret was unavailable. This revision removes that dependency. Next task is to verify the hosted run and published snapshot.
