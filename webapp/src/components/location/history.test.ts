import { describe, expect, it } from 'vitest';
import type { Row } from '~/utils/meteostat';
import {
  accumulate,
  autoResolution,
  completeYears,
  commonDirection,
  comparison,
  compassIndex,
  defaultRange,
  fillGaps,
  isAllowed,
  nextRange,
  parseRange,
  rangeQuery,
  resolutionOf,
  rowNormals,
  shiftRange,
  summarize,
  timeTicks,
  type Resolution
} from './history';

const range = (text: string) => parseRange(text)!;

describe('parseRange', () => {
  it('reads the date range of the URL', () => {
    expect(rangeQuery(range('2026-01-01/2026-01-31'))).toBe('2026-01-01/2026-01-31');
    expect(rangeQuery(range('2026-01-05'))).toBe('2026-01-05/2026-01-05');
    expect(rangeQuery(range('2026-02-01/2026-01-01'))).toBe('2026-01-01/2026-02-01');
  });
  it('rejects anything else', () => {
    for (const value of ['', 'x', '2026-13-01/2026-14-01', '2026-02-31', undefined, ['a']])
      expect(parseRange(value)).toBeNull();
  });
});

describe('resolution', () => {
  it('depends on the length of the range', () => {
    expect(autoResolution(range('2026-01-01/2026-01-07'))).toBe('hourly');
    expect(autoResolution(range('2026-01-01/2026-12-31'))).toBe('daily');
    expect(autoResolution(range('2000-01-01/2026-12-31'))).toBe('monthly');
    expect(autoResolution(range('1950-01-01/2026-12-31'))).toBe('annual');
    expect(isAllowed('annual', range('2020-01-01/2022-12-31'))).toBe(true);
    expect(isAllowed('annual', range('2020-01-01/2021-12-31'))).toBe(false);
  });
  it('stays within the limits of the API', () => {
    expect(isAllowed('hourly', range('2026-01-01/2026-01-30'))).toBe(true);
    expect(isAllowed('hourly', range('2026-01-01/2026-01-31'))).toBe(false);
    expect(isAllowed('daily', range('2010-01-01/2026-01-31'))).toBe(false);
    expect(resolutionOf('hourly', range('2025-01-01/2026-01-31'))).toBe('daily');
    expect(resolutionOf('monthly', range('2025-01-01/2026-01-31'))).toBe('monthly');
    expect(resolutionOf('monthly', range('2026-01-01/2026-01-05'))).toBe('hourly');
  });
});

describe('defaultRange', () => {
  const today = new Date(2026, 6, 15, 13);
  const byDefault = (resolution: any, last: string | null = null) =>
    rangeQuery(defaultRange(resolution, last === null ? null : new Date(`${last}T00:00`), today));
  it('ends with the last complete day, month or year', () => {
    expect(byDefault('hourly')).toBe('2026-07-08/2026-07-14');
    expect(byDefault('daily')).toBe('2025-07-15/2026-07-14');
    expect(byDefault('monthly')).toBe('2023-07-01/2026-06-30');
    expect(byDefault('annual')).toBe('1996-01-01/2025-12-31');
  });
  it('ends with the last data if there are none in this period', () => {
    expect(byDefault('hourly', '2026-07-08')).toBe('2026-07-08/2026-07-14');
    expect(byDefault('hourly', '2026-07-07')).toBe('2026-07-01/2026-07-07');
    expect(byDefault('daily', '2026-07-07')).toBe('2025-07-15/2026-07-14');
    expect(byDefault('daily', '2011-07-31')).toBe('2010-08-01/2011-07-31');
    expect(byDefault('monthly', '2003-02-10')).toBe('2000-03-01/2003-02-28');
    expect(byDefault('annual', '1980-05-01')).toBe('1951-01-01/1980-12-31');
  });
  it('suits the resolution, also at the end of a month', () => {
    for (const resolution of ['hourly', 'daily', 'monthly', 'annual'] as const)
      for (const day of [new Date(2026, 11, 31), new Date(2028, 1, 29), new Date(2026, 0, 1)])
        expect(isAllowed(resolution, defaultRange(resolution, null, day))).toBe(true);
    expect(rangeQuery(defaultRange('monthly', null, new Date(2026, 11, 31)))).toBe('2023-12-01/2026-11-30');
  });
});

describe('shiftRange', () => {
  const shift = (text: string, direction: 1 | -1, resolution: Resolution = 'daily') =>
    rangeQuery(shiftRange(range(text), direction, resolution));
  it('keeps calendar months and years', () => {
    expect(shift('2026-03-01/2026-03-31', -1)).toBe('2026-02-01/2026-02-28');
    expect(shift('2026-02-01/2026-02-28', 1)).toBe('2026-03-01/2026-03-31');
    expect(shift('2024-01-01/2024-12-31', -1)).toBe('2023-01-01/2023-12-31');
    expect(shift('2023-02-01/2024-01-31', 1)).toBe('2024-02-01/2025-01-31');
  });
  it('only goes on to periods with data', () => {
    const next = (text: string, resolution: any) => {
      const result = nextRange(range(text), resolution, new Date(2026, 11, 31, 12));
      return result && rangeQuery(result);
    };
    expect(next('1996-01-01/2025-12-31', 'annual')).toBeNull();
    expect(next('1966-01-01/1995-12-31', 'annual')).toBe('1996-01-01/2025-12-31');
    expect(next('2023-12-01/2026-11-30', 'monthly')).toBeNull();
    expect(next('2022-12-01/2025-11-30', 'monthly')).toBe('2025-12-01/2028-11-30');
    expect(next('2025-12-31/2026-12-30', 'daily')).toBe('2026-12-31/2027-01-07');
    expect(next('2026-12-01/2026-12-31', 'daily')).toBe('2027-01-01/2027-01-31');
    expect(next('2026-12-24/2026-12-30', 'hourly')).toBe('2026-12-31/2027-01-06');
    expect(next('2027-01-02/2027-01-08', 'hourly')).toBeNull();
  });
  it('keeps hourly ranges short enough', () => {
    expect(shift('2026-06-01/2026-06-30', 1, 'hourly')).toBe('2026-07-01/2026-07-30');
    expect(shift('2026-06-01/2026-06-30', -1, 'hourly')).toBe('2026-05-02/2026-05-31');
  });
  it('moves other ranges by their length', () => {
    expect(shift('2026-03-02/2026-03-08', -1)).toBe('2026-02-23/2026-03-01');
    expect(shift('2026-03-02/2026-03-02', 1)).toBe('2026-03-03/2026-03-03');
  });
});

describe('fillGaps', () => {
  it('adds missing days and months', () => {
    const days = fillGaps([{ time: '2026-01-02', temp: 1 }], 'daily', range('2026-01-01/2026-01-03'));
    expect(days).toEqual([
      { time: '2026-01-01', temp: null },
      { time: '2026-01-02', temp: 1 },
      { time: '2026-01-03', temp: null }
    ]);
    const years = fillGaps([{ time: '2021', temp: 1 }], 'annual', range('2020-05-01/2022-12-31'));
    expect(years).toEqual([
      { time: '2020', temp: null },
      { time: '2021', temp: 1 },
      { time: '2022', temp: null }
    ]);
    const months = fillGaps([{ time: '2025-12', temp: 1 }], 'monthly', range('2025-11-15/2026-01-03'));
    expect(months.map((m) => m.time)).toEqual(['2025-11', '2025-12', '2026-01']);
  });
  const hours = (day: string, skip: number[], offsets: (h: number) => string): Row[] =>
    Array.from({ length: 24 }, (_, h) => h)
      .filter((h) => !skip.includes(h))
      .map((h) => ({ time: `${day}T${String(h).padStart(2, '0')}:00:00${offsets(h)}`, temp: h }));
  it('adds missing hours, but none that the clock skips', () => {
    const plain = fillGaps(
      hours('2026-01-01', [5], () => '+01:00'),
      'hourly',
      range('2026-01-01/2026-01-01')
    );
    expect(plain).toHaveLength(24);
    expect(plain[5]).toEqual({ time: '2026-01-01T05:00', temp: null });
    const spring = fillGaps(
      hours('2026-03-29', [2], (h) => (h < 2 ? '+01:00' : '+02:00')),
      'hourly',
      range('2026-03-29/2026-03-29')
    );
    expect(spring).toHaveLength(23);
  });
  it('keeps the repeated hour in autumn and time zones off by half an hour', () => {
    const autumn = [
      { time: '2026-10-25T02:00:00+02:00', temp: 1 },
      { time: '2026-10-25T02:00:00+01:00', temp: 2 }
    ];
    expect(fillGaps(autumn, 'hourly', range('2026-10-25/2026-10-25'))).toHaveLength(25);
    const india = fillGaps([{ time: '2026-01-01T05:30:00+05:30', temp: 1 }], 'hourly', range('2026-01-01/2026-01-01'));
    expect(india).toHaveLength(24);
    expect(india[5].temp).toBe(1);
  });
  it('is empty without any data', () => {
    // Venezuela moved its clocks from -04:30 to -04:00 on 1 May 2016, 02:30
    const caracas = [
      { time: '2016-05-01T00:30:00-04:30', temp: 1 },
      { time: '2016-05-01T01:30:00-04:30', temp: 2 },
      { time: '2016-05-01T03:00:00-04:00', temp: 3 },
      { time: '2016-05-01T05:00:00-04:00', temp: 4 }
    ];
    const filled = fillGaps(caracas, 'hourly', range('2016-05-01/2016-05-01'));
    expect(filled.slice(0, 5).map((row) => [row.time.slice(11), row.temp])).toEqual([
      ['00:30', 1],
      ['01:30', 2],
      ['03:00', 3],
      ['04:00', null],
      ['05:00', 4]
    ]);
    expect(fillGaps([], 'daily', range('2026-01-01/2026-01-03'))).toEqual([]);
  });
});

describe('values', () => {
  const rows: Row[] = [
    { time: '2026-01-01', temp: 2, prcp: 5 },
    { time: '2026-01-02', temp: null, prcp: null },
    { time: '2026-01-03', temp: 4, prcp: 1 }
  ];
  it('summarizes a column', () => {
    expect(summarize(rows, 'temp')).toMatchObject({
      count: 2,
      mean: 3,
      min: { value: 2 },
      max: { time: '2026-01-03' }
    });
    expect(summarize(rows, 'pres')).toBeNull();
  });
  it('compares only the days with data', () => {
    const compared: Row[] = [
      { ...rows[0], anomalies: { prcp: rows[0].prcp! - 1, temp: rows[0].temp! - 2 } },
      { ...rows[1], anomalies: { prcp: null, temp: null } },
      { ...rows[2], anomalies: { prcp: 0, temp: 2 } },
      { time: '2026-01-04', prcp: 9 }
    ];
    expect(comparison(compared, 'prcp')).toEqual({ value: 6, normal: 2 });
    expect(comparison(compared, 'temp')).toEqual({ value: 3, normal: 2 });
    expect(comparison(rows, 'temp')).toBeNull();
  });
  it('completes the normals of missing rows', () => {
    const day = (time: string, normal?: number): Row =>
      normal === undefined ? { time } : { time, temp: 7.1, anomalies: { temp: 7.1 - normal } };
    const days = [day('2026-01-01', 2), day('2026-01-02'), day('2026-01-03'), day('2026-01-04', 5), day('2026-01-05')];
    expect(rowNormals(days, 'temp', 'daily')).toEqual([2, 3, 4, 5, null]);
    // Unknown normals and long gaps stay open
    expect(rowNormals([days[0], { time: '2026-01-02', temp: 7 }, days[3]], 'temp', 'daily')).toEqual([2, null, 5]);
    const long = [days[0], ...Array.from({ length: 40 }, () => day('2026-02-01')), days[3]];
    expect(rowNormals(long, 'temp', 'daily').filter((v) => v !== null)).toEqual([2, 5]);
    const months = [day('2025-01'), day('2025-02', 3), day('2025-12')];
    expect(rowNormals(months, 'temp', 'monthly', { temp: [1, 3, ...Array(10).fill(null)] })).toEqual([1, 3, null]);
    expect(rowNormals(months, 'temp', 'monthly', null)).toEqual([null, null, null]);
    expect(rowNormals([day('2024'), day('2025', 9)], 'temp', 'annual')).toEqual([9, 9]);
  });
  it('accumulates between the first and the last value', () => {
    expect(accumulate([null, 1, null, 2, null])).toEqual([null, 1, 1, 3, null]);
  });
  it('finds the most common wind direction', () => {
    expect(commonDirection([350, 10, 180], [5, 5, 30])).toBe(0);
    expect(commonDirection([90, 180, null], [3, 8, 3])).toBe(180);
    // Calm hours don't count
    expect(commonDirection([90, 90, 270], [0, 0, 4])).toBe(270);
    expect(commonDirection([90, null], [0, 5])).toBeNull();
    expect([0, 22, 23, 180, 338, 360].map(compassIndex)).toEqual([0, 0, 1, 4, 0, 0]);
  });
});

describe('timeTicks', () => {
  const days = (count: number) =>
    Array.from({ length: count }, (_, i) => new Date(Date.UTC(2020, 0, 1 + i)).toISOString().slice(0, 10));
  it('chooses round positions', () => {
    const year = days(366);
    expect(timeTicks(year, 'daily', 9).map((t) => year[t.index])).toEqual([
      '2020-01-01',
      '2020-03-01',
      '2020-05-01',
      '2020-07-01',
      '2020-09-01',
      '2020-11-01'
    ]);
    const decade = days(3653);
    expect(timeTicks(decade, 'daily', 6).every((t) => t.kind === 'year')).toBe(true);
    const hours = Array.from({ length: 24 }, (_, h) => `2026-01-01T${String(h).padStart(2, '0')}:00`);
    expect(timeTicks(hours, 'hourly', 9).map((t) => t.index)).toEqual([0, 3, 6, 9, 12, 15, 18, 21]);
  });
  it('never exceeds the maximum', () => {
    for (const count of [1, 2, 5, 14, 31, 61, 90, 400, 1100, 3660]) {
      for (const max of [4, 5, 9]) {
        const ticks = timeTicks(days(count), 'daily', max);
        expect(ticks.length).toBeLessThanOrEqual(max);
        expect(ticks.length).toBeGreaterThan(0);
      }
    }
  });
});

describe('annual values', () => {
  it('leaves out the current year', () => {
    const range = { start: new Date(2023, 0, 1), end: new Date(2026, 11, 31) };
    expect(completeYears(range, new Date(2026, 11, 30))).toEqual([2023, 2024, 2025]);
  });

  it('labels round years', () => {
    const times = Array.from({ length: 90 }, (_, i) => String(1936 + i));
    expect(timeTicks(times, 'annual', 9).map(({ index }) => times[index])).toEqual([
      '1940',
      '1950',
      '1960',
      '1970',
      '1980',
      '1990',
      '2000',
      '2010',
      '2020'
    ]);
  });
});
