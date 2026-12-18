// Read-only display adapter. Supply the loaded grades.json object.
export const profileURL = 'https://raw.githubusercontent.com/BryceHaase8/kstate-mbb-data-feed/refs/heads/skill-grades-feed/profiles.json';

export async function loadProfiles(grades, fetcher = fetch) {
  const empty = () => null;
  try {
    const response = await fetcher(profileURL, {
      cache: 'no-store', credentials: 'omit', signal: AbortSignal.timeout(12000)
    });
    if (!response.ok) return empty;
    const data = await response.json();
    if (data.version !== 4 || data.season !== grades.season ||
        !data.through || data.through !== grades.through ||
        data.count !== grades.count || Object.keys(data.players).length !== data.count) return empty;
    return (athleteId, teamId) => {
      const key = String(athleteId) + ':' + String(teamId);
      const row = data.players[key];
      if (!grades.grades[key] || !row || !['Guard','Wing','Forward','Big'].includes(row.position) ||
          !(row.archetype === null || typeof row.archetype === 'string') ||
          !Array.isArray(row.traits) || row.traits.length > 6 ||
          !row.traits.every(s => typeof s === 'string')) return null;
      return {position:row.position, archetype:row.archetype, traits:[...row.traits]};
    };
  } catch {
    return empty;
  }
}
