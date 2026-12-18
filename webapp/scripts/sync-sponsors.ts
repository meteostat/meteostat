/**
 * Regenerates src/data/sponsors.json from GitHub Sponsors and Patreon, and the sponsors block
 * (Gold and Silver) and research block (RESEARCH_INSTITUTIONS) in the repository README. Run by the Webapp Sync Sponsors workflow:
 *
 *   SPONSORS_GH_TOKEN=… PATREON_TOKEN=… PATREON_CAMPAIGN_ID=… npx tsx scripts/sync-sponsors.ts
 *
 *  - SPONSORS_GH_TOKEN: classic token of clampr with the read:org and read:user scopes (clampr owns the meteostat
 *    org; GitHub shows sponsorship details of an account only to its own token)
 *  - PATREON_TOKEN: creator access token (https://www.patreon.com/portal/registration/register-clients)
 *  - PATREON_CAMPAIGN_ID: the campaign's id
 *
 * A platform without its token keeps its current entries, so `npx tsx scripts/sync-sponsors.ts`
 * alone only refreshes the README blocks (e.g. after editing src/sponsors/overrides.json).
 */
import fs from 'node:fs';
import {
  BACKER_DAYS,
  TIER_ORDER,
  compareSponsors,
  isListed,
  mergeSponsors,
  renderReadmeBlock,
  tierForAmount,
  updateReadme,
  renderResearchBlock,
  README_START,
  README_END,
  RESEARCH_START,
  RESEARCH_END,
  type Overrides,
  type Platform,
  type Sponsor
} from '../src/sponsors/index.ts';

const DATA = new URL('../src/data/sponsors.json', import.meta.url);
const OVERRIDES = new URL('../src/sponsors/overrides.json', import.meta.url);
const README = new URL('../../README.md', import.meta.url);

const DAY_MS = 24 * 60 * 60 * 1000;
const date = (value: string | null | undefined) => value?.slice(0, 10) || undefined;
const withScheme = (url: string) => (/^https?:\/\//.test(url) ? url : `https://${url}`);

/* GitHub Sponsors ---------------------------------------------------------- */

interface GitHubSponsorship {
  isActive: boolean;
  isOneTimePayment: boolean;
  privacyLevel: 'PUBLIC' | 'PRIVATE';
  createdAt: string;
  tier: { monthlyPriceInCents: number } | null;
  sponsorEntity: {
    __typename: 'User' | 'Organization';
    login: string;
    name: string | null;
    url: string;
    avatarUrl: string;
    websiteUrl: string | null;
  } | null;
}

/** Sponsored accounts: the org, and the maintainer's personal account that older sponsorships go to */
const GITHUB_ACCOUNTS = ['meteostat', 'clampr'];

const GITHUB_QUERY = `
query ($login: String!, $after: String) {
  repositoryOwner(login: $login) {
    ... on Sponsorable {
      sponsorshipsAsMaintainer(first: 100, after: $after, activeOnly: false) {
        pageInfo { hasNextPage endCursor }
        nodes {
          isActive
          isOneTimePayment
          privacyLevel
          createdAt
          tier { monthlyPriceInCents }
          sponsorEntity {
            __typename
            ... on User { login name url avatarUrl(size: 200) websiteUrl }
            ... on Organization { login name url avatarUrl(size: 200) websiteUrl }
          }
        }
      }
    }
  }
}`;

async function githubSponsors(token: string, now: Date): Promise<Sponsor[]> {
  const sponsorships: GitHubSponsorship[] = [];
  for (const login of GITHUB_ACCOUNTS) {
    let after: string | null = null;
    do {
      const response = await fetch('https://api.github.com/graphql', {
        method: 'POST',
        headers: {
          authorization: `Bearer ${token}`,
          'content-type': 'application/json',
          'user-agent': 'meteostat-webapp'
        },
        body: JSON.stringify({ query: GITHUB_QUERY, variables: { login, after } })
      });
      const json: any = await response.json();
      if (!response.ok || json.errors) throw new Error(`GitHub: ${JSON.stringify(json.errors ?? json)}`);
      const connection = json.data.repositoryOwner.sponsorshipsAsMaintainer;
      sponsorships.push(...connection.nodes);
      after = connection.pageInfo.hasNextPage ? connection.pageInfo.endCursor : null;
    } while (after);
  }

  const backerSince = new Date(now.getTime() - BACKER_DAYS * DAY_MS).toISOString();
  const sponsors: Sponsor[] = [];
  for (const s of sponsorships) {
    const entity = s.sponsorEntity;
    if (!entity || s.privacyLevel !== 'PUBLIC') continue;
    let tier: Sponsor['tier'];
    if (s.isOneTimePayment) {
      if (s.createdAt < backerSince) continue;
      tier = 'backer';
    } else {
      if (!s.isActive) continue;
      tier = tierForAmount((s.tier?.monthlyPriceInCents ?? 0) / 100);
    }
    const isOrg = entity.__typename === 'Organization';
    sponsors.push({
      id: `github:${entity.login}`,
      name: entity.name || entity.login,
      // Organizations link to their website, people to their GitHub profile
      url: isOrg && entity.websiteUrl ? withScheme(entity.websiteUrl) : entity.url,
      avatar: entity.avatarUrl,
      tier,
      platform: 'github',
      since: date(s.createdAt)
    });
  }
  return sponsors;
}

/* Patreon ------------------------------------------------------------------ */

async function patreonSponsors(token: string, campaign: string): Promise<Sponsor[]> {
  const params = new URLSearchParams({
    include: 'user,currently_entitled_tiers',
    'fields[member]':
      'full_name,patron_status,currently_entitled_amount_cents,pledge_cadence,pledge_relationship_start',
    'fields[user]': 'full_name,image_url,url',
    'fields[tier]': 'amount_cents',
    'page[count]': '1000'
  });
  let next: string | null = `https://www.patreon.com/api/oauth2/v2/campaigns/${campaign}/members?${params}`;
  const members: any[] = [];
  const included = new Map<string, any>();
  while (next) {
    const response = await fetch(next, {
      headers: { authorization: `Bearer ${token}`, 'user-agent': 'meteostat-webapp' }
    });
    const json: any = await response.json();
    if (!response.ok) throw new Error(`Patreon: ${JSON.stringify(json.errors ?? json)}`);
    members.push(...json.data);
    for (const item of json.included ?? []) included.set(`${item.type}:${item.id}`, item);
    next = json.links?.next ?? null;
  }

  const sponsors: Sponsor[] = [];
  for (const member of members) {
    const a = member.attributes;
    if (a.patron_status !== 'active_patron') continue;
    // Tier prices are monthly; currently_entitled_amount_cents covers the whole cadence (12 months for annual pledges)
    const tierCents = (member.relationships?.currently_entitled_tiers?.data ?? []).map(
      (ref: { id: string }) => included.get(`tier:${ref.id}`)?.attributes?.amount_cents ?? 0
    );
    const cents = Math.max(0, ...tierCents) || (a.currently_entitled_amount_cents ?? 0) / (a.pledge_cadence || 1);
    if (!cents) continue;
    const userRef = member.relationships?.user?.data;
    const user = userRef ? included.get(`user:${userRef.id}`)?.attributes : undefined;
    sponsors.push({
      id: `patreon:${userRef?.id ?? member.id}`,
      name: a.full_name || user?.full_name || 'Patreon member',
      url: user?.url,
      avatar: user?.image_url,
      tier: tierForAmount(cents / 100),
      platform: 'patreon',
      since: date(a.pledge_relationship_start)
    });
  }
  return sponsors;
}

/* Main --------------------------------------------------------------------- */

const now = new Date();
const current: Sponsor[] = JSON.parse(fs.readFileSync(DATA, 'utf8'));
const keep = (platform: Platform) => current.filter((sponsor) => sponsor.platform === platform);

const { SPONSORS_GH_TOKEN, PATREON_TOKEN, PATREON_CAMPAIGN_ID } = process.env;
if (!SPONSORS_GH_TOKEN) console.warn('SPONSORS_GH_TOKEN is not set: keeping the current GitHub sponsors');
if (!PATREON_TOKEN || !PATREON_CAMPAIGN_ID) {
  console.warn('PATREON_TOKEN or PATREON_CAMPAIGN_ID is not set: keeping the current Patreon sponsors');
}

const overrides: Overrides = JSON.parse(fs.readFileSync(OVERRIDES, 'utf8'));
const github = SPONSORS_GH_TOKEN ? await githubSponsors(SPONSORS_GH_TOKEN, now) : keep('github');
const patreonAll =
  PATREON_TOKEN && PATREON_CAMPAIGN_ID ? await patreonSponsors(PATREON_TOKEN, PATREON_CAMPAIGN_ID) : keep('patreon');
// Patrons are opt-in (overrides.json `include`): the others don't go into the public sponsors.json at all
const patreon = patreonAll.filter((sponsor) => isListed(sponsor, overrides));

// One entry per sponsor: the highest tier wins
const byId = new Map<string, Sponsor>();
for (const sponsor of [...github, ...patreon]) {
  const existing = byId.get(sponsor.id);
  if (!existing || TIER_ORDER.indexOf(sponsor.tier) < TIER_ORDER.indexOf(existing.tier)) byId.set(sponsor.id, sponsor);
}
const sponsors = [...byId.values()].sort(compareSponsors);
fs.writeFileSync(DATA, JSON.stringify(sponsors, null, 2) + '\n');
console.log(
  `sponsors.json: ${github.length} from GitHub, ${patreon.length} of ${patreonAll.length} from Patreon (opted in)`
);

let readme = fs.readFileSync(README, 'utf8');
const blocks = [
  [
    'sponsors',
    renderReadmeBlock(mergeSponsors(sponsors, overrides, now.toISOString().slice(0, 10))),
    README_START,
    README_END
  ],
  ['research', renderResearchBlock(), RESEARCH_START, RESEARCH_END]
] as const;
for (const [name, block, start, end] of blocks) {
  const updated = updateReadme(readme, block, [start, end]);
  if (updated === null) throw new Error(`README.md: ${name} markers not found`);
  readme = updated;
}
fs.writeFileSync(README, readme);
