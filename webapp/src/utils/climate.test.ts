import { describe, expect, it } from 'vitest';
import {
  annualValue,
  baselinePeriod,
  decades,
  koppen,
  lastCompleteMonth,
  linearTrend,
  monthlyMeans,
  movingAverage,
  normalValues,
  rankOf,
  recentAnomalies,
  recentChange,
  STRIPES_NO_DATA,
  STRIPES_PALETTE,
  trimIsolated,
  warmingStripes,
  yearValues,
  normalPeriods
} from './climate';
import type { Row } from './meteostat';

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

const NORMALS = Array(12).fill(10);

describe('months', () => {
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
    const rows = monthly(2025, 2026, (y, m) => (y === 2026 && m === 2 ? null : 12)).slice(0, 15);
    const result = recentAnomalies(rows, NORMALS, 'temp', '2026-04', 6);
    expect(result.map((m) => m.time)).toEqual(['2025-11', '2025-12', '2026-01', '2026-02', '2026-03', '2026-04']);
    expect(result.map((m) => m.anomaly)).toEqual([2, 2, 2, null, 2, null]);
    expect(result[0].percent).toBe(120);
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

  it('calculates trends', () => {
    const noise = (year: number) => Math.sin(year * 7.3) * 0.5;
    const warming = linearTrend(
      yearValues(
        annual(1950, 2025, (y) => 10 + (y - 1950) * 0.03 + noise(y)),
        'temp'
      )
    );
    expect(warming?.perDecade).toBeCloseTo(0.3, 1);
    expect(warming?.significant).toBe(true);
    expect(warming?.at(1950)).toBeCloseTo(10, 0);
    const flat = linearTrend(
      yearValues(
        annual(1950, 2025, (y) => 10 + noise(y)),
        'temp'
      )
    );
    expect(flat?.significant).toBe(false);
    expect(
      linearTrend(
        yearValues(
          annual(2000, 2025, (y) => y),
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

describe('climate classification', () => {
  // Normals 1991–2020 (rounded) of well-known climates
  const cases: Array<[string, string, number[], number[], number]> = [
    [
      'Frankfurt',
      'Cfb',
      [2, 3, 7, 11, 15, 19, 21, 20, 16, 11, 6, 3],
      [44, 39, 39, 37, 60, 55, 64, 61, 48, 50, 47, 55],
      50
    ],
    [
      'Singapore',
      'Af',
      [27, 27, 28, 28, 29, 29, 28, 28, 28, 28, 27, 27],
      [222, 105, 151, 164, 164, 136, 145, 143, 127, 168, 253, 334],
      1
    ],
    [
      'Mumbai',
      'Aw',
      [24, 25, 27, 29, 30, 29, 28, 27, 28, 29, 28, 26],
      [0, 0, 0, 0, 10, 540, 800, 500, 340, 80, 10, 5],
      19
    ],
    ['Cairo', 'BWh', [14, 15, 18, 22, 25, 28, 29, 29, 27, 24, 20, 15], [5, 4, 4, 1, 0, 0, 0, 0, 0, 1, 4, 6], 30],
    ['Denver', 'BSk', [0, 1, 5, 9, 14, 20, 24, 23, 18, 11, 5, 0], [10, 11, 23, 43, 55, 43, 53, 41, 34, 25, 16, 9], 40],
    [
      'San Francisco',
      'Csb',
      [11, 12, 13, 13, 14, 15, 15, 16, 17, 16, 13, 11],
      [112, 105, 78, 41, 17, 5, 1, 2, 2, 24, 60, 126],
      38
    ],
    [
      'Moscow',
      'Dfb',
      [-6, -6, -1, 7, 13, 17, 20, 18, 12, 6, 0, -5],
      [53, 44, 39, 37, 61, 78, 84, 78, 66, 70, 52, 51],
      56
    ],
    [
      'Beijing',
      'Dwa',
      [-3, 1, 8, 15, 21, 25, 27, 26, 21, 14, 5, -1],
      [2, 6, 9, 24, 36, 71, 175, 140, 62, 29, 13, 2],
      40
    ],
    ['Nuuk', 'ET', [-8, -8, -8, -3, 1, 5, 7, 7, 4, 0, -3, -6], [60, 50, 50, 50, 50, 60, 80, 90, 90, 70, 70, 60], 64],
    ['Vostok', 'EF', [-32, -44, -58, -65, -66, -65, -67, -68, -66, -57, -43, -32], Array(12).fill(2), -78],
    [
      'Sydney',
      'Cfa',
      [23, 23, 22, 19, 16, 14, 13, 14, 17, 19, 20, 22],
      [91, 131, 117, 114, 100, 142, 80, 75, 63, 67, 90, 73],
      -34
    ],
    [
      'Santiago',
      'Csb',
      [21, 20, 18, 15, 12, 9, 9, 10, 12, 15, 17, 20],
      [0, 1, 3, 15, 50, 90, 60, 50, 25, 12, 6, 3],
      -33
    ]
  ];

  it.each(cases)('%s: %s', (_, expected, temp, prcp, latitude) => {
    expect(koppen(temp, prcp, latitude)).toBe(expected);
  });

  it('needs all months', () => {
    expect(koppen([...Array(11).fill(1), null], Array(12).fill(1), 0)).toBeNull();
  });
});

describe('normalPeriods', () => {
  const rows = (first: number, last: number, key = 'temp') =>
    Array.from({ length: last - first + 1 }, (_, i) => ({ time: String(first + i), [key]: 10 })) as any[];
  it('goes back to older periods for closed stations', () => {
    expect(normalPeriods(rows(1961, 2025))[0]).toEqual([1991, 2020]);
    expect(normalPeriods(rows(1961, 2010))).toEqual([
      [1981, 2010],
      [1971, 2000],
      [1961, 1990]
    ]);
    // 25 of 30 years aren't enough for normals, so the next one is needed as well
    expect(normalPeriods(rows(1961, 1995, 'prcp'))).toEqual([
      [1971, 2000],
      [1961, 1990]
    ]);
    expect(normalPeriods(rows(2005, 2025))).toEqual([]);
  });
});
