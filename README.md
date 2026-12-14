# V8 daily roster staging update

Built for Portal_V8_ARCHETYPES_TRAITS_TEST.zip on December 14, 2026.

Extract this patch, open Build.html in a current browser, select the original ZIP and choose Build and download ZIP. The installer works locally. It checks SHA-256 hashes on the seven affected files. The page bundles fflate 0.8.2 under its MIT license. Stage the resulting archive privately. The original website and private player files stay outside this repository.

Alternatively, with Python 3 run `python apply.py Portal_V8_ARCHETYPES_TRAITS_TEST.zip Portal_V8_Daily_Roster_TEST.zip` from the extracted folder. Use a new output filename. The browser and Python installers produced matching contents across all 440 files in testing.

## Daily behavior

The open, visible Roster Tool checks the ESPN archive manifest every 15 minutes. A changed publication triggers a full build using the 2027 roster identity map and 128 game log files, about 6 MB uncompressed in the test. The browser keeps the last validated result when possible. Partial or older archives are rejected. On failure it retries after a minute while open. The tool never automatically alters staff minute assignments on a data refresh.

Team Strengths uses the existing dated grade and role feeds independently. All 20 skills use planned minutes divided by covered minutes, excluding zero minutes and missing grades. Select a skill to see the individual grades and role details. The projection engine does not add skill grades a second time. Financial scenarios and player drawer data remain separate.

## Experimental model

Only current verified DI games with two matched teams, plausible minutes and possessions, and matching point totals are used. Team possessions average both sides' FGA + 0.475 FTA − offensive rebounds + turnovers. The home adjustment is 1.5 points per side and the iterative opponent adjustment shrinks toward four league-average games. National ranks substitute the scenario for Kansas State among current teams.

Each player's offense and defense start from the source team's adjusted efficiency relative to the league. Credit depends on minutes. Centered production adjustments use scoring relative to shooting attempts, assists, offensive rebounds and turnovers on offense, and steals, blocks, defensive rebounds and fouls on defense. Rates shrink toward team averages over 160 minutes. Both components are centered so a team's observed minutes reproduce its adjusted ratings. These are planning estimates that include teammates and scheme. They do not isolate causal player value. Box data misses important defensive work. Transfers may carry excessive source-team credit. Coefficients and simulated uncertainty are provisional assumptions.

Auto-fill uses observed minutes and the new estimates. Manual scenarios allow up to 40 unverified minutes at league average with a warning. More than 40 missing minutes or a rotation outside 200 total and 40 per player pauses projections. No stored BPR, recruiting score, staff rating, NIL estimate or old opponent ratings enter the new forecast. Existing descriptive metrics elsewhere remain distinct.

The 10,000 simulations use the included full-season schedule, current opponent estimates, performance variation and the current No. 51 team as a bubble benchmark. WAB ≥ 0 is a threshold frequency. NCAA selection probabilities, remaining-season predictions and transfer-specific calibration remain out of scope for this experiment.

## Checks

With the December 13 archive, the model retained 1,848 games, 365 teams and 5,119 players with usable minutes. A December 5 cutoff predicted 208 of 277 subsequent DI game winners through December 13. Brier loss was 0.160 vs 0.211 for venue alone. This small retrospective check tests team strength only. Multi-season transfer and selection validation remain outstanding.

Run node PATH/validate.cjs from a fixture directory containing rosterlive (the fast 2027 roster JSON) and public/portal_game_logs_2027 for the December 13 snapshot. Checked date advancement with unchanged minutes, interrupted load, recovery and rollback. Chromium checks used captured feeds and the embedded grade backup. Checked 20 grades, drilldown, missing player minutes, zero minutes, 200-minute auto-fill and roster reordering. Live scheduled grade and role publication remains unverified.

Next step is private website staging with live feeds and staff comparison of realistic rotations.
