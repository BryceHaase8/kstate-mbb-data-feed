# V8 Roster Tool staging patch

Extract the patch. From the extracted folder run the following with Python 3, or give ChatGPT this patch and the current site archive together.

    python apply.py "Portal_V8_Skill_Grades_CONNECTED_TEST_WITH_BACKUP (1).zip" "Portal_Rotation_Staging.zip"

Use the resulting staging archive for review. The patch reads a root-level V8 ZIP and leaves it intact. It updates index.html and app.js, replaces skill-grades.js and adds rotation.css. Review any custom widget edits before replacing it. Unexpected application hooks stop the patch. No upload or deployment occurs.

## Audit on December 14, 2026

Tested the saved V8 Connected Grades build. The requested backup ZIP was unavailable for direct comparison. In Chromium with an isolated roster fixture the default plan had 13 entries and zero assigned minutes. Duplicate prevention, allocation to 200 minutes for eight players, duplication, zeroing the copy and restoring the original passed. Planned spend remained unchanged. The existing nine box-score estimates can be blank without game logs. A request already running could skip new roster additions. The patch queues a follow-up and verified all eight IDs with delayed synthetic game logs.

## Interpretation and verification

Rotation skills sits between Team Strengths and Roster Economics. Each grade is the rounded sum of player grades times assigned minutes divided by graded minutes. Only positive minutes and exact Division I athlete and current team keys count. Missing records are listed separately. These averages describe a rotation and do not predict team statistics. Existing strength estimates, budget, projections and auto-fill formulas remain intact. Select a skill to rank the rotation and see roles, creator responsibilities and defensive assignments.

Chromium checks passed for all 20 averages before and after a minute change, blank rotation, 25 of 35 minutes covered, player drilldown and panel width at 390px. Used the grade backup with the remote grade request blocked and a local copy of published roles. No live staff writes, hosted scheduling, financial model validation or production deployment tested.

Next step is a staging check on the current ZIP with both feeds enabled.
