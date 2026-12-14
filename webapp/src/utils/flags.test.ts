import { describe, expect, it } from 'vitest';
import { flagUrl } from './flags';
import { safeDecode } from './url';

describe('flagUrl', () => {
  it('uses the country code, or the placeholder for invalid codes', () => {
    expect(flagUrl('DE')).toBe('/assets/flags/4x3/de.svg');
    expect(flagUrl('')).toBe('/assets/flags/4x3/xx.svg');
    expect(flagUrl(undefined)).toBe('/assets/flags/4x3/xx.svg');
    expect(flagUrl('../x')).toBe('/assets/flags/4x3/xx.svg');
  });
});

describe('safeDecode', () => {
  it('decodes, and returns malformed input unchanged', () => {
    expect(safeDecode('caf%C3%A9')).toBe('café');
    expect(safeDecode('100%')).toBe('100%');
  });
});
