# Website integration prompt

Use the attached latest Kansas State Portal website ZIP. Integrate the V4.2 player profiles into the existing player header and recruiting filters. Preserve the rest of the site, including the roster projections, skill grades and Possession Battle. Keep the current styling and mobile layout unless I provide design instructions. Return a complete ZIP ready for a manual Netlify upload, with index.html at the root. Do not deploy.

Load this public JSON alongside the existing grades, once per data refresh.

https://raw.githubusercontent.com/BryceHaase8/kstate-mbb-data-feed/refs/heads/skill-grades-feed/profiles.json

The file uses schema version 4. Match season and through to grades.json. Join players by the exact ESPN athlete and team pair using players[athleteId + ":" + teamId]. Never match by name. An optional tested JavaScript adapter is available at https://github.com/BryceHaase8/kstate-mbb-data-feed/blob/archetypes-v4/research_qa/skill_grades/website_profiles.mjs

- Show the single archetype string on the Archetype line. Show the ordered traits array on its own Traits line separated by centered dots. Allow wrapping. Render as text. Hide null archetypes and empty traits independently.
- Retain Who He Guards and Also guards from the existing roles.json defense and alternate fields. The new position field describes a functional position. Keep it separate from listed position and defensive assignments.
- Use the feed to populate searchable archetype and trait filters. Support matching all selected traits. Keep all players in unfiltered results, including those without classifications.
- Clear stale labels on player switches. On a network error or mismatched date, preserve the existing experience and retry on the next data refresh. Never carry a previous player's labels forward. Do not calculate roles, expose confidence, or hardcode examples.
- Test desktop and mobile, rapid player changes, missing profiles, the same athlete on another team, null archetypes with valid traits, multiple filters, reset, and an offline feed. Verify the existing grade and defensive displays remain intact.
