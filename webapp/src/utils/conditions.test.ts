import { describe, expect, it } from 'vitest';
import { commonCondition } from './conditions';

describe('commonCondition', () => {
  it('finds the most common icon', () => {
    // Overcast and cloudy have the same icon
    expect(commonCondition([1, 1, 3, 4, 4, null])).toBe(4);
    expect(commonCondition([2, 7, 8, 9])).toBe(9);
  });
  it('prefers the more severe one if there are as many', () => {
    expect(commonCondition([1, 25])).toBe(25);
    expect(commonCondition([25, 1])).toBe(25);
  });
  it('needs a known condition', () => {
    expect(commonCondition([null, 0, 99])).toBeNull();
    expect(commonCondition([])).toBeNull();
  });
});
