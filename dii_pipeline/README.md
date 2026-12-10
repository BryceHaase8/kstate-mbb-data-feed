# Consolidated DII data pipeline

Imported from the validated private DII pipeline at b3f1d39ac67b116ef9d8d4268b14c55ec4b7a241.
All source files and factual baselines are under dii_pipeline; the sole website publication is public/dii_live.json. Existing DI workflows and assets remain untouched.
The V8 seed is AES-GCM encrypted to the existing protected NIL_MODEL_KEY-derived receiver. Only public factual stats and final policy-adjusted estimates are emitted. Never commit raw model coefficients, role-price anchors, model keys or staff data.
The full workflow runs after the daily scheduled time (11:17 UTC), and can be dispatched manually. No additional repository credential is required for website reads. A missing authorized MASSEY_DII_CSV_URL retains last-good rankings and is explicitly reported. Do not interpret retained ranks as live ratings.
The private DII repo is retained as a backup until the consolidated national refresh and website integration pass.
