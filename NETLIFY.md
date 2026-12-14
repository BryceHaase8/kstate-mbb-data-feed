# Netlify staging

Open Netlify.html locally and select Portal_V8_Daily_Roster_TEST.zip. Extract the resulting Portal_V8_Netlify_Roster_V1.zip into an empty directory. Keep the site private. Only the installer belongs in this public repository.

From the folder containing netlify.toml, use Node 22 or newer with the Netlify CLI. Run `npx netlify-cli login`, `npx netlify-cli link`, then `npx netlify-cli status` to confirm the existing project. Run `npx netlify-cli deploy --build` for a draft. Preserve the project's environment variables and access controls. Verify the draft is staff-only before using staff data. Confirm grades, roles, projections and shared roster reads. Review the draft before publishing. Keep the existing deploy for rollback.

For a Git-connected site, use a branch in the existing private website repository to create a deploy preview instead. Keep netlify.toml at the project root. The static drop uploader cannot package the source functions.
