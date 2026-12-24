# Current Impact V4 RC2 • Dec 24 2026
Branch impact-v4-audit from ca87aa3. Private candidate. Keep V3 live and the original prospective forecasts untouched.

Use the [RC1 replay](IMPACT_CURRENT.md) with --current. The refresh now generates history00.json and writes impact-current-rc2.json separately. Reader expects current-v4-rc2. A positive historical anchor missing ranking qualification can raise the starting estimate. When it does, replace the blend with the current-season-only estimate through 10 minutes per appearance and taper that replacement linearly to zero at 18. Apply the score difference equally to both scaled components before peer stabilization, keeping learned lineup terms fixed. Recentering can move unaffected players slightly. No team, position or individual overrides.

Dec 23 inputs identified 332 direct adjustments. Among them 24 previous estimates reached +3 versus 10 after. Among all 231 listed centers below 18 MPG the respective counts were 9 and 7. No blanket center adjustment.

## Historical paths
Regenerate the 07 and 13 extracts per IMPACT_HISTORY.md. Run python impact_prior_audit.py FIXTURES PAST_LOGS. Cached dated inputs used in this run. Hold the eligibility gate fixed. Reset score replaces the starting value and its mixing weight while keeping the historically smoothed current box estimate. Reset box changes only the smoothed box estimate at the existing weight. Intermediate values use rounded site outputs.

| Model | Dec 9–13 | Dec 14–22 | Pooled error reduction % |
|---|---:|---:|---:|
| RC1 | .26990 | .25953 | .26316 |
| Reset score | .27191 | .25072 | .25813 |
| Reset box | .26892 | .25866 | .26225 |
| RC2 both | .26879 | .24895 | .25589 |
| RC2 plus halving positive defense for centers below 18 MPG | .27136 | .24675 | .25536 |

395 reused games. Paired game bootstrap 95% interval for RC2 minus RC1 was −.01862 to +.00330 percentage points. Center test versus RC2 was −.00603 to +.00518. These tests establish neither improved prediction nor a systematic center bias. RC2 is a role-sensitive alternative. Independent test pending. 35 unit tests and the 5,334-row candidate reader passed. Refresh wrapper syntax checked.

**Next task** — Compare RC2 with RC1 prospectively on new games, separately tracking the directly affected group.

## Prospective comparison • Dec 24, impact-v4-audit from b0dc22d
Locked the Dec 23 private forecasts, 5,334 IDs and 332 affected players. Use impact_prospective.py freeze PRIVATE_DEC23 PRIVATE_LOCK once and evaluate UPDATED_EXPORT PRIVATE_LOCK on refreshed verified lineup fixtures. Retain the original lock outside Git. Digest pinned in code. First 400 verified games after Dec 23 by date then game ID. Primary metric is RC2 minus RC1 reduction in weighted within-game squared error. Secondary checks include V3 split evenly and games with affected players on court. Do not infer individual effects from this subgroup. Separate from the older Dec 22 comparison. Six earlier games used for functional checks only. No eligible new games at feed 6d68db3. No production changes.

Next task remains the prospective comparison above.
