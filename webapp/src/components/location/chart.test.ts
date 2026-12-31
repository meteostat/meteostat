import { describe, expect, it } from 'vitest';
import { dailyNormal, withAlpha } from './chart';

describe('dailyNormal', () => {
  const normals = [0, 10, 20, 20, 20, 20, 20, 20, 20, 20, 20, 10];

  it('has the value of the month in its middle', () => {
    expect(dailyNormal(normals, '2026-01-16')).toBeCloseTo(0, 0);
    expect(dailyNormal(normals, '2026-02-14')).toBeCloseTo(10, 0);
  });

  it('changes evenly between the months, also at the turn of the year', () => {
    const end = dailyNormal(normals, '2026-01-31')!;
    const start = dailyNormal(normals, '2026-02-01')!;
    expect(end).toBeCloseTo(4.8, 1);
    expect(start - end).toBeLessThan(0.5);
    expect(dailyNormal(normals, '2026-12-31')).toBeCloseTo(5, 0);
    expect(dailyNormal(normals, '2027-01-01')).toBeCloseTo(5, 0);
  });

  it('is unknown without the normals', () => {
    expect(dailyNormal([null, ...normals.slice(1)], '2026-01-10')).toBeNull();
  });
});

describe('withAlpha', () => {
  it('adds transparency to both notations', () => {
    expect(withAlpha('#ff0080', 0.5)).toBe('rgba(255,0,128,0.5)');
    expect(withAlpha('rgb(1,2,3)', 0.5)).toBe('rgba(1,2,3,0.5)');
  });
});
