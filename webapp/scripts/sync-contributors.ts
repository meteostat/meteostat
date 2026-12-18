/**
 * Regenerates src/data/contributors.json (About page): the top CONTRIBUTOR_LIMIT contributors of CONTRIBUTOR_REPOS on GitHub.
 * Run by the Webapp Sync Contributors workflow, or by hand:
 *
 *   GITHUB_TOKEN=… npx tsx scripts/sync-contributors.ts
 *
 * GITHUB_TOKEN is optional (public data), but raises GitHub's rate limit.
 */
import fs from 'node:fs';
import {
  CONTRIBUTOR_LIMIT,
  CONTRIBUTOR_REPOS,
  mergeContributors,
  type GitHubContributor
} from '../src/contributors/index.ts';

const DATA = new URL('../src/data/contributors.json', import.meta.url);
const { GITHUB_TOKEN } = process.env;

async function contributors(repo: string): Promise<GitHubContributor[]> {
  const all: GitHubContributor[] = [];
  let url: string | undefined = `https://api.github.com/repos/${repo}/contributors?per_page=100`;
  while (url) {
    const response: Response = await fetch(url, {
      headers: {
        Accept: 'application/vnd.github+json',
        'User-Agent': 'meteostat-webapp',
        ...(GITHUB_TOKEN ? { Authorization: `Bearer ${GITHUB_TOKEN}` } : {})
      }
    });
    if (!response.ok) throw new Error(`GitHub ${repo}: ${response.status} ${await response.text()}`);
    all.push(...((await response.json()) as GitHubContributor[]));
    url = response.headers.get('link')?.match(/<([^>]+)>;\s*rel="next"/)?.[1];
  }
  return all;
}

const merged = mergeContributors(await Promise.all(CONTRIBUTOR_REPOS.map(contributors))).slice(0, CONTRIBUTOR_LIMIT);
fs.writeFileSync(DATA, JSON.stringify(merged, null, 2) + '\n');
console.log(`contributors.json: ${merged.length} contributors from ${CONTRIBUTOR_REPOS.join(', ')}`);
