import { describe, expect, it } from 'vitest';
import {
  mergeSponsors,
  renderReadmeBlock,
  sponsorsByTier,
  tierForAmount,
  tierLink,
  SPONSOR_LINKS,
  updateReadme,
  renderResearchBlock,
  RESEARCH_START,
  RESEARCH_END,
  RESEARCH_INSTITUTIONS,
  README_END,
  README_START,
  type Overrides,
  type Sponsor
} from './index.ts';

const sponsor = (id: string, tier: Sponsor['tier'], extra: Partial<Sponsor> = {}): Sponsor => ({
  id,
  name: id,
  tier,
  platform: 'github',
  ...extra
});

const none: Overrides = { sponsors: [], patch: {}, exclude: [], include: [] };

describe('tierForAmount', () => {
  it('matches the highest tier the amount reaches', () => {
    expect(tierForAmount(250)).toBe('gold');
    expect(tierForAmount(100)).toBe('gold');
    expect(tierForAmount(99)).toBe('silver');
    expect(tierForAmount(20)).toBe('silver');
    expect(tierForAmount(5)).toBe('bronze');
    expect(tierForAmount(3)).toBe('backer');
  });
});

describe('mergeSponsors', () => {
  it('sorts by tier, then by start date', () => {
    const merged = mergeSponsors(
      [
        sponsor('a', 'bronze', { since: '2024-01-01' }),
        sponsor('b', 'gold'),
        sponsor('c', 'bronze', { since: '2022-01-01' })
      ],
      none,
      '2026-12-18'
    );
    expect(merged.map((s) => s.id)).toEqual(['b', 'c', 'a']);
  });

  it('applies patches, exclusions and manual sponsors', () => {
    const overrides: Overrides = {
      sponsors: [
        { ...sponsor('manual:acme', 'silver'), platform: 'bank' },
        { ...sponsor('manual:old', 'backer'), until: '2026-01-01' },
        { ...sponsor('manual:new', 'backer'), until: '2027-06-01' }
      ],
      patch: { a: { name: 'Acme', logo: 'https://example.com/logo.svg' } },
      exclude: ['b'],
      include: []
    };
    const merged = mergeSponsors([sponsor('a', 'gold'), sponsor('b', 'silver')], overrides, '2026-12-18');
    expect(merged.map((s) => s.id)).toEqual(['a', 'manual:acme', 'manual:new']);
    expect(merged[0]).toMatchObject({ name: 'Acme', logo: 'https://example.com/logo.svg' });
    expect(merged[2]).not.toHaveProperty('until');
  });

  it('lists Patreon patrons only when they opted in', () => {
    const patron = (id: string) => sponsor(id, 'bronze', { platform: 'patreon' });
    const overrides: Overrides = { ...none, include: ['patreon:1', 'patreon:3'], exclude: ['patreon:3'] };
    const merged = mergeSponsors(
      [patron('patreon:1'), patron('patreon:2'), patron('patreon:3')],
      overrides,
      '2026-12-18'
    );
    expect(merged.map((s) => s.id)).toEqual(['patreon:1']);
  });
});

describe('README block', () => {
  it('lists Gold and Silver sponsors only', () => {
    const block = renderReadmeBlock([
      sponsor('g', 'gold', { name: 'Gold & Co', url: 'https://gold.example', logo: 'https://img.example/g.png' }),
      sponsor('s', 'silver', { name: 'Silver', avatar: 'https://img.example/s.png' }),
      sponsor('b', 'bronze', { name: 'Bronze' })
    ]);
    expect(block).toContain('<a href="https://gold.example"><img src="https://img.example/g.png" alt="Gold &amp; Co"');
    // Avatars are no logos: the name instead
    expect(block).toMatch(/SILVER SPONSORS[\s\S]*Silver/);
    expect(block).not.toContain('s.png');
    expect(block).not.toContain('Bronze');
    expect(block.startsWith(README_START) && block.endsWith(README_END)).toBe(true);
  });

  it('replaces the block between the markers', () => {
    const readme = `# Title\n\n${README_START}\nold\n${README_END}\n\n## Next\n`;
    expect(updateReadme(readme, `${README_START}\nnew\n${README_END}`)).toBe(
      `# Title\n\n${README_START}\nnew\n${README_END}\n\n## Next\n`
    );
    expect(updateReadme('# No markers', 'x')).toBeNull();
  });

  it('groups sponsors by tier', () => {
    const groups = sponsorsByTier([sponsor('a', 'gold'), sponsor('b', 'backer')]);
    expect(groups.gold).toHaveLength(1);
    expect(groups.silver).toHaveLength(0);
    expect(groups.backer).toHaveLength(1);
  });
});

describe('tierLink', () => {
  it('preselects the tier when its id is known', () => {
    expect(tierLink('github', { github: 698556 })).toBe(
      'https://github.com/sponsors/meteostat/sponsorships?tier_id=698556'
    );
    expect(tierLink('patreon', { patreon: 123 })).toBe('https://www.patreon.com/checkout/meteostat?rid=123');
  });

  it('falls back to the sponsor page', () => {
    expect(tierLink('patreon', { github: 698556 })).toBe(SPONSOR_LINKS.patreon);
  });
});

describe('renderReadmeBlock logos', () => {
  it('makes site paths absolute', () => {
    const block = renderReadmeBlock([sponsor('github:acme', 'gold', { logo: '/assets/sponsors/acme.svg' })]);
    expect(block).toContain('src="https://meteostat.net/assets/sponsors/acme.svg"');
  });
});

describe('renderResearchBlock', () => {
  it('links the first institutions to their papers', () => {
    const block = renderResearchBlock(2);
    const [first, second, third] = RESEARCH_INSTITUTIONS;
    expect(block).toContain(`\n- [${first.name}](https://doi.org/${first.doi})\n`);
    expect(block).toContain(`- [${second.name}](`);
    expect(block).not.toContain(third.name);
    expect(block.startsWith(RESEARCH_START) && block.endsWith(RESEARCH_END)).toBe(true);
  });

  it('replaces its own markers in the README', () => {
    const readme = `${RESEARCH_START}\nold\n${RESEARCH_END}`;
    expect(updateReadme(readme, renderResearchBlock(), [RESEARCH_START, RESEARCH_END])).toBe(renderResearchBlock());
  });
});
