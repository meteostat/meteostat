import { describe, expect, it } from 'vitest';
import { stripeTicks, wrapText } from './image';

describe('wrapText', () => {
  const wrap = (text: string, width: number) => wrapText(text, width, (part) => part.length);
  it('breaks lines between words', () => {
    expect(wrap('Data: Meteostat, NOAA', 40)).toEqual(['Data: Meteostat, NOAA']);
    expect(wrap('Data: Meteostat, NOAA', 16)).toEqual(['Data: Meteostat,', 'NOAA']);
    expect(wrap('Donaudampfschifffahrt', 5)).toEqual(['Donaudampfschifffahrt']);
  });
});

describe('stripeTicks', () => {
  const stripes = (first: number, last: number) =>
    Array.from({ length: last - first + 1 }, (_, i) => ({ year: first + i })) as any[];
  it('shows both ends and round years in between', () => {
    const ticks = stripeTicks(stripes(1935, 2025));
    expect(ticks.map((tick) => tick.year)).toEqual([1935, 1960, 1980, 2000, 2025]);
    expect([ticks[0].position, ticks.at(-1)!.position]).toEqual([0, 1]);
    expect(stripeTicks([])).toEqual([]);
  });
});
