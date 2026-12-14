# Roster Tool release plan

## Version 1 scope

Compare hypothetical 200-minute Kansas State rotations on the same full-season schedule. Staff assignments control the forecast. Show offense, defense, national rank, expected wins, wins above bubble (WAB), skills and lineup coverage. Keep observed player data and planned minutes distinct. Do not add unverified lineup effects to expected wins.

## Release checks

1. Verify both daily workflows on GitHub and observe a later matched source date reach the browser. Confirm all three dates, athlete and team joins, last good fallback and recovery without resetting plans. On December 14 both workflows were active with zero recorded runs. Grades covered December 12 and roles and games December 13.
2. Replay the private staging build against live feeds. Compare a baseline, a single-player swap and a transfer-heavy plan at 200 minutes. Test zero minutes, partial coverage, unverified players at 40 and 41 minutes, invalid inputs, duplicate players, save/reload, shared scenarios, desktop and phone. Verify a pure price change leaves basketball outputs unchanged. Confirm rank and simulation changes reflect the same rotation and measure run-to-run noise.
3. Freeze the current rules and check the next dated games against the previous model. Track defense, expected wins and simulated win-range coverage. Use historical errors to explain precision. Make the schedule season and missing-minute policy visible. Review with staff before production.
4. Keep WAB clearly labeled. A separate NCAA bid probability needs automatic bids, field-size and eligibility rules, selection-date data and out-of-season calibration against actual selections. Keep this separate from the initial release unless explicitly required.

## Saved for later — Recruiting Needs and Player Fit

Start from the staff's chosen scenario. Compare a recruit with the specific players whose minutes change, holding total minutes at 200. Show changes in skill grades, archetype and lineup coverage, offense, defense, national rank, expected wins and planned NIL spend. Include tournament probability only once calibrated. Rank candidates by marginal improvement for Kansas State and cost, show tradeoffs, and never overwrite the baseline. Keep price out of basketball projections.

Next task — verify the daily workflows from source publication through a live staging refresh.
