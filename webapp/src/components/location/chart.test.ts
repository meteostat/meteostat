import { describe, expect, it } from 'vitest';
import { withAlpha } from './chart';

describe('withAlpha', () => {
  it('adds transparency to both notations', () => {
    expect(withAlpha('#ff0080', 0.5)).toBe('rgba(255,0,128,0.5)');
    expect(withAlpha('rgb(1,2,3)', 0.5)).toBe('rgba(1,2,3,0.5)');
  });
});
