# Collective Portal Site — development protocol

## Start here
Read [PROJECT_STATUS.md](PROJECT_STATUS.md) first. For Skill Grades, use the active research branch named in PROJECT_STATUS.md and read that branch's AGENTS.md, PROJECT_STATUS.md and SKILL_GRADES.md. Read only the relevant skill section in RESEARCH_METHODS.md and filter metric_dictionary.csv by skill_id; use linked historical findings/checkpoints rather than recovering old chats. Original Phase 1 research is archived under research_qa/skill_grades/phase1_research/. Historical archive status is not the current checkpoint. The repository is the technical source of truth; do not reconstruct old chats or re-ingest research attachments unless indispensable. When working on an active research branch, carry these rules forward and update its checkpoint there.

## Execution
- Deliver one clearly defined, usable milestone per request. "Continue" means the immediate next task in the checkpoint, not a broader research program.
- Favor implementation over more research once the data and method are sufficient. Use existing infrastructure, data feeds and approved methodologies; avoid new services or architectures unless needed and approved.
- Inspect only relevant files and changed dependencies; filter tool responses before returning them. Process large datasets in code and report aggregate results, targeted examples and errors, not full payloads. Use a coding workspace for large local runs where available.
- Keep experimental work isolated. Preserve existing UI behavior, prior fixes, data contracts and automated refreshes. Test the changed behavior and relevant regressions. Do not change staff-maintained data, merge to main, or deploy to Netlify without explicit approval.
- Treat this repository as public: do not commit credentials, raw proprietary Synergy data, staff notes, sensitive player-level exports or private model coefficients. Keep approved private inputs/outputs in their existing authorized storage.

## Context-efficient model development (mandatory)
- Separate model development from model execution: design formulas, write reusable scripts and let code grade the full population. Never load full datasets, shards or large player-level outputs into the conversation.
- When establishing an unfamiliar input, inspect its schema and at most five sample rows; use the metric dictionary and existing validated loaders for known inputs. Do not repeatedly inspect validated sources.
- Perform all joins, cleaning, aggregation, modeling, calibration and validation programmatically in a coding workspace or existing repository execution environment. Filter tool results before they enter conversation context; do not transfer national data through chat or repeated connector calls. If no suitable execution environment is available, implement the model and report the unrun validation honestly rather than ingesting raw data.
- Return compact aggregate validation results (coverage, distributions, reliability, correlations, test outcomes and exceptions) and no more than 10–15 representative players per milestone unless explicitly requested. Use automated tests instead of manually reviewing large player lists.
- Reuse existing processing functions, research findings and approved methodologies. Do not repeat completed research unless new evidence challenges it.
- Prioritize a working statistical model over new infrastructure, extensive documentation or exploratory work. Keep checkpoints concise and stop after the next functional milestone. Preserve methodological rigor and all existing safeguards; context efficiency is not a reason to weaken validation or invent results.

## End of milestone
Update the relevant checkpoint with date, branch/commit, delivered feature, tests (including failures/unrun tests), open issues and exactly one next task. Keep PROJECT_STATUS.md concise; replace stale status instead of appending a transcript. Link detailed work rather than copying it. If a checkpoint is on another branch, give the exact branch/path. Never claim tests or writes succeeded without verification.

User-facing response: accomplishment, validation, blockers/decisions and exact next step. No production merge/deploy by default.
