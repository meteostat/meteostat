/** Repositories whose contributors are listed on the About page */
export const CONTRIBUTOR_REPOS = ['meteostat/meteostat', 'meteostat/weather-stations'];

/** How many contributors the About page shows */
export const CONTRIBUTOR_LIMIT = 10;

export interface Contributor {
  login: string;
  /** Commits across CONTRIBUTOR_REPOS */
  contributions: number;
}

/** A contributor as returned by GitHub's `GET /repos/{owner}/{repo}/contributors` */
export interface GitHubContributor {
  login?: string;
  type?: string;
  contributions: number;
}

/** People only (no bots), one entry per login, most contributions first, then by name */
export function mergeContributors(lists: GitHubContributor[][]): Contributor[] {
  const totals = new Map<string, Contributor>();
  for (const entry of lists.flat()) {
    if (!entry.login || entry.type !== 'User' || entry.login.endsWith('[bot]')) continue;
    const key = entry.login.toLowerCase();
    const existing = totals.get(key);
    if (existing) existing.contributions += entry.contributions;
    else totals.set(key, { login: entry.login, contributions: entry.contributions });
  }
  return [...totals.values()].sort(
    (a, b) => b.contributions - a.contributions || a.login.localeCompare(b.login, 'en', { sensitivity: 'base' })
  );
}
