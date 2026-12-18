import platformSponsors from '~/data/sponsors.json';
import overrides from './overrides.json';
import { mergeSponsors, sponsorsByTier, type Overrides, type Sponsor } from './index';

/** All listed sponsors (platforms and overrides), highest tier first */
export const sponsors: Sponsor[] = mergeSponsors(
  platformSponsors as Sponsor[],
  overrides as Overrides,
  new Date().toISOString().slice(0, 10)
);

export const sponsorGroups = sponsorsByTier(sponsors);
