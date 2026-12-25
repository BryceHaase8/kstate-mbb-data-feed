# System Fit V5 staging
2026-12-25, system-fit-staging from 35cca1b9. Local candidate only. The read-only workflow follows Refresh Player Profiles. Requires private FIT_PARAMETERS JSON, never check in values. The numeric artifact is not a website publication. Use readFit with a matching grades snapshot, keyed by athlete:team. On errors preserve the last matched pair or hide the feature. The second numeric field is a grade for the Rotation Lab, not true shooting percentage.

Local tests covered December 17 and 22 inputs, 5595 players each, exact preview parity on original inputs, six one-point changes after latest facts, no Kansas State changes, stale and mismatched date rejection, corrupt row rejection. YAML parsed. Hosted workflow and website integration untested. No change to projections. Pregame minutes proxy across 212 games reduced attempt margin MAE from 10.352 to 9.979 with mean Possession Battle, but bootstrap interval for change included zero. Point margin error rose from 18.953 to 19.007.

Next task is a hosted staging rehearsal after secure parameter provisioning.
