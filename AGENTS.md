# Collective Portal Site — development protocol

## Start here
Read [PROJECT_STATUS.md](PROJECT_STATUS.md) first. For Skill Grades, then read [SKILL_GRADES.md](SKILL_GRADES.md) and the linked latest checkpoint only if needed. The repository is the technical source of truth; do not reconstruct old chats or re-ingest research attachments unless indispensable. When working on an active research branch, carry these rules forward and update its checkpoint there.

## Execution
- Deliver one clearly defined, usable milestone per request. "Continue" means the immediate next task in the checkpoint, not a broader research program.
- Favor implementation over more research once the data and method are sufficient. Use existing infrastructure, data feeds and approved methodologies; avoid new services or architectures unless needed and approved.
- Inspect only relevant files and changed dependencies; filter tool responses before returning them. Process large datasets in code and report aggregate results, targeted examples and errors, not full payloads. Use a coding workspace for large local runs where available.
- Keep experimental work isolated. Preserve existing UI behavior, prior fixes, data contracts and automated refreshes. Test the changed behavior and relevant regressions. Do not change staff-maintained data, merge to main, or deploy to Netlify without explicit approval.
- Treat this repository as public: do not commit credentials, raw proprietary Synergy data, staff notes, sensitive player-level exports or private model coefficients. Keep approved private inputs/outputs in their existing authorized storage.

## End of milestone
Update the relevant checkpoint with date, branch/commit, delivered feature, tests (including failures/unrun tests), open issues and exactly one next task. Keep PROJECT_STATUS.md concise; replace stale status instead of appending a transcript. Link detailed work rather than copying it. If a checkpoint is on another branch, give the exact branch/path. Never claim tests or writes succeeded without verification.

User-facing response: accomplishment, validation, blockers/decisions and exact next step. No production merge/deploy by default.
