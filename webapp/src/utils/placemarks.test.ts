import { describe, expect, it } from 'vitest';
import { encodePlacemark, isPlacemark } from './placemarks';

describe('isPlacemark', () => {
  it('accepts encoded coordinates', () => {
    expect(isPlacemark(encodePlacemark(50.11, 8.68))).toBe(true);
    expect(isPlacemark(encodePlacemark(-33.87, -151.21))).toBe(true);
  });

  it('rejects place slugs', () => {
    expect(isPlacemark('frankfurt')).toBe(false);
    expect(isPlacemark('berlin')).toBe(false); // six letters, but not valid coordinates
    expect(isPlacemark('zermatt')).toBe(false);
  });
});
