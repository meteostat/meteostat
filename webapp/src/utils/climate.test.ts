import { describe, expect, it } from 'vitest';
import {
  annualValue,
  baselinePeriod,
  decades,
  isOlderPeriod,
  lastCompleteMonth,
  monthlyMeans,
  movingAverage,
  normalValues,
  rankOf,
  recentMonths,
  recentChange,
  STRIPES_NO_DATA,
  STRIPES_PALETTE,
  trimIsolated,
  warmingStripes,
  yearValues,
  yearsPerMonth
} from './climate';
import type { Row, SeriesMeta } from './meteostat';

const annual = (from: number, to: number, value: (year: number) => number | null): Row[] =>
  Array.from({ length: to - from + 1 }, (_, i) => ({ time: String(from + i), temp: value(from + i) }));

const monthly = (from: number, to: number, value: (year: number, month: number) => number | null): Row[] => {
  const rows: Row[] = [];
  for (let year = from; year <= to; year++)
    for (let month = 1; month <= 12; month++)
      rows.push({
        time: `${year}-${String(month).padStart(2, '0')}`,
        temp: value(year, month),
        prcp: value(year, month)
      });
  return rows;
};

describe('months', () => {
  it('counts the years of a period with a value', () => {
    const rows = monthly(1985, 2025, (year, month) => (month === 7 || year < 1995 ? 20 : null));
    expect(yearsPerMonth(rows, 'temp', [1991, 2020])).toEqual([4, 4, 4, 4, 4, 4, 30, 4, 4, 4, 4, 4]);
  });

  it('finds the latest complete month', () => {
    expect(lastCompleteMonth(new Date(2026, 11, 30))).toBe('2026-11');
    expect(lastCompleteMonth(new Date(2026, 0, 1))).toBe('2025-12');
  });

  it('reads normals by month', () => {
    const rows = [
      { time: 2, temp: 3 },
      { time: 12, temp: null }
    ] as unknown as Row[];
    expect(normalValues(rows, 'temp')).toEqual([null, 3, ...Array(10).fill(null)]);
  });

  it('compares the last months with the normals, across years and with gaps', () => {
    const rows = monthly(2025, 2026, (y, m) => (y === 2026 && m === 2 ? null : 12))
      .slice(0, 15)
      .map((row) => ({ ...row, anomalies: { temp: row.temp == null ? null : 2 } }));
    const meta = { normals: { temp: [11, 13, ...Array(10).fill(10)] } } as SeriesMeta;
    const result = recentMonths({ data: rows, meta }, 'temp', '2026-04', 6);
    expect(result.map((m) => m.time)).toEqual(['2025-11', '2025-12', '2026-01', '2026-02', '2026-03', '2026-04']);
    expect(result.map((m) => m.anomaly)).toEqual([2, 2, 2, null, 2, null]);
    expect(result[0].percent).toBe(120);
    expect(result.map((m) => m.normal)).toEqual([10, 10, 11, 13, 10, 10]);
    expect(recentMonths({ data: rows, meta: { ...meta, normals: null } }, 'temp', '2026-04', 1)[0].normal).toBeNull();
  });

  it('sums or averages years only if complete', () => {
    expect(annualValue('prcp', Array(12).fill(10))).toBe(120);
    expect(annualValue('temp', Array(12).fill(10))).toBe(10);
    expect(annualValue('temp', [...Array(11).fill(10), null])).toBeNull();
  });
});

describe('ranks', () => {
  const values = Array.from({ length: 30 }, (_, i) => ({ year: 1991 + i, value: i }));

  it('counts from both ends', () => {
    expect(rankOf(values, 2020)).toEqual({ fromTop: 1, fromBottom: 30, count: 30, since: 1991 });
    expect(rankOf(values, 1991)?.fromBottom).toBe(1);
  });

  it('shares ranks between equal values', () => {
    expect(rankOf([...values, { year: 2021, value: 29 }], 2021)?.fromTop).toBe(1);
  });

  it('needs enough years', () => {
    expect(rankOf(values.slice(0, 19), 1995)).toBeNull();
    expect(rankOf(values, 2024)).toBeNull();
  });
});

describe('years', () => {
  it('fills missing years', () => {
    const rows: Row[] = [
      { time: '2000', temp: 1 },
      { time: '2003', temp: 2 },
      { time: '2005', temp: null }
    ];
    expect(yearValues(rows, 'temp')).toEqual([
      { year: 2000, value: 1 },
      { year: 2001, value: null },
      { year: 2002, value: null },
      { year: 2003, value: 2 }
    ]);
    expect(yearValues(rows, 'prcp')).toEqual([]);
  });

  it('drops isolated early years', () => {
    const values = yearValues([{ time: '1850', temp: 1 }, ...annual(1950, 2000, () => 5)], 'temp');
    expect(trimIsolated(values)[0].year).toBe(1950);
    expect(
      trimIsolated(
        yearValues(
          annual(1950, 1960, () => 5),
          'temp'
        )
      )
    ).toHaveLength(11);
    // Always patchy: the last years aren't more of a record than the others
    const patchy = yearValues(
      annual(1942, 2023, (y) => (y % 4 === 0 || y >= 2020 ? 27 : null)),
      'temp'
    );
    expect(trimIsolated(patchy)).toEqual(patchy);
  });

  it('prefers 1961–1990 as reference period', () => {
    const of = (from: number) =>
      baselinePeriod(
        yearValues(
          annual(from, 2025, () => 1),
          'temp'
        )
      );
    expect(of(1900)).toEqual([1961, 1990]);
    expect(of(1967)).toEqual([1961, 1990]); // 24 of 30 years
    expect(of(1968)).toEqual([1971, 2000]);
    expect(of(2000)).toBeNull();
  });

  it('compares the last ten years with the reference period', () => {
    const values = yearValues(
      annual(1961, 2025, (y) => (y >= 2016 ? 12 : 10)),
      'temp'
    );
    expect(recentChange(values)).toMatchObject({ baseline: [1961, 1990], recent: [2016, 2025], change: 2 });
    // The last ten years are part of the only available reference period
    expect(
      recentChange(
        yearValues(
          annual(1991, 2018, () => 10),
          'temp'
        )
      )
    ).toBeNull();
  });

  it('smooths with gaps at the edges', () => {
    const smooth = movingAverage(
      yearValues(
        annual(2000, 2020, (y) => y),
        'temp'
      )
    );
    expect(smooth[10]).toBeCloseTo(2010);
    expect(smooth[0]).toBeNull();
    expect(smooth[2]).not.toBeNull();
  });

  it('leaves out the last decade of a closed station without enough years', () => {
    const closed = (to: number) =>
      decades(
        yearValues(
          annual(1950, to, () => 5),
          'temp'
        ),
        2025
      );
    expect(closed(1975).map((d) => [d.start, d.ongoing])).toEqual([
      [1950, false],
      [1960, false]
    ]);
    expect(closed(1978).at(-1)).toMatchObject({ start: 1970, years: 9, ongoing: false });
  });

  it('averages decades', () => {
    const result = decades(
      yearValues(
        annual(1965, 2025, (y) => Math.floor(y / 10)),
        'temp'
      ),
      2025
    );
    // The 1960s have five years only
    expect(result.map((d) => [d.start, d.value, d.ongoing])).toEqual([
      [1970, 197, false],
      [1980, 198, false],
      [1990, 199, false],
      [2000, 200, false],
      [2010, 201, false],
      [2020, 202, true]
    ]);
  });

  it('averages months of a period', () => {
    const rows = monthly(1961, 1990, (y, m) => (m === 1 && y < 1970 ? null : m));
    expect(monthlyMeans(rows, 'temp', [1961, 1990]).slice(0, 3)).toEqual([null, 2, 3]);
  });
});

describe('warming stripes', () => {
  it('colours years by their difference from the reference period', () => {
    const values = yearValues(
      annual(1961, 2025, (y) => (y === 2000 ? null : y > 2000 ? 14 : 10 + (y % 2 ? 0.5 : -0.5))),
      'temp'
    );
    const stripes = warmingStripes(values, [1961, 1990]);
    expect(stripes.at(-1)).toMatchObject({ year: 2025, anomaly: 4, color: STRIPES_PALETTE.at(-1) });
    expect(stripes.find((s) => s.year === 2000)?.color).toBe(STRIPES_NO_DATA);
    expect(STRIPES_PALETTE.indexOf(stripes[0].color)).toBeGreaterThan(7);
    expect(warmingStripes(values, [1900, 1930])).toEqual([]);
  });
});

describe('isOlderPeriod', () => {
  it('only recognises periods before the latest', () => {
    expect(isOlderPeriod({ end: 2000 })).toBe(true);
    expect(isOlderPeriod({ end: 2020 })).toBe(false);
  });
});
