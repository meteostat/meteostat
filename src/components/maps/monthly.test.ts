import { describe, expect, it } from 'vitest';
import {
  firstMonthlyDate,
  formatMonth,
  lastMonthlyDate,
  monthlyDate,
  monthlySteps,
  nextMonth,
  parseMonth,
  shiftMonth,
  yearRange
} from './monthly';
import { utcDate } from './daily';
import { buildObservations, valueAt, type ObservationRow } from './observations';
import { findParameter, parametersFor, convert, formatValue } from './parameters';

const utc = (iso: string) => new Date(`${iso}T00:00:00Z`).getTime();

describe('monthly dates', () => {
  const now = new Date(2026, 11, 13, 10).getTime();

  it('parses months and dates of a month', () => {
    expect(parseMonth('2026-11')).toBe('2026-11-01');
    expect(parseMonth('2026-11-30')).toBe('2026-11-01');
    expect(parseMonth('2026-02-30')).toBeNull();
    expect(parseMonth('2026-13')).toBeNull();
    expect(parseMonth('2026')).toBeNull();
    expect(parseMonth(undefined)).toBeNull();
  });

  it('offers months up to the previous one', () => {
    expect(firstMonthlyDate()).toBe('1900-01-01');
    expect(lastMonthlyDate(now)).toBe('2026-11-01');
    expect(lastMonthlyDate(new Date(2027, 0, 5).getTime())).toBe('2026-12-01');
  });

  it('falls back to the previous month for missing or unavailable months', () => {
    expect(monthlyDate('1990-07', now)).toBe('1990-07-01');
    expect(monthlyDate('2026-11', now)).toBe('2026-11-01');
    expect(monthlyDate('2026-12', now)).toBe('2026-11-01');
    expect(monthlyDate('1899-12', now)).toBe('2026-11-01');
    expect(monthlyDate(undefined, now)).toBe('2026-11-01');
  });

  it('shifts and formats months', () => {
    expect(shiftMonth('2026-01-01', -1)).toBe('2025-12-01');
    expect(shiftMonth('2026-12-01', 1)).toBe('2027-01-01');
    expect(formatMonth(utc('2026-03-01'))).toBe('2026-03');
    expect(nextMonth(utc('2026-12-01'))).toBe(utc('2027-01-01'));
  });

  it('covers the year of a month', () => {
    expect(yearRange('2026-05-01')).toEqual([utc('2026-01-01'), utc('2027-01-01')]);
  });
});

describe('monthlySteps', () => {
  const [from, to] = yearRange('2025-06-01');

  it('lists the months of the year', () => {
    const steps = monthlySteps(from, to, utc('2025-12-01'));
    expect(steps).toHaveLength(12);
    expect(steps[0]).toBe(utc('2025-01-01'));
    expect(steps[11]).toBe(utc('2025-12-01'));
  });

  it('ends with the newest month with data', () => {
    expect(monthlySteps(from, to, utc('2025-03-01'))).toEqual(['2025-01-01', '2025-02-01', '2025-03-01'].map(utc));
    expect(monthlySteps(from, to, null)).toEqual([]);
  });
});

describe('monthly series', () => {
  it('stores a year of months (in hours) and finds values only at their month', () => {
    const rows: ObservationRow[] = [
      ['10637', new Date(utc('2026-01-01')), null, 1.2, 40],
      ['10637', new Date(utc('2026-11-01')), null, 6.5, null]
    ];
    const stations = [{ id: '10637', name: 'Frankfurt', country: 'DE', latitude: 50.05, longitude: 8.6 }];
    const data = buildObservations(rows, ['temp', 'prcp'], stations, 'en', Infinity, 60 * 60 * 1000);
    // January is more than 45 days (of minutes) before November
    expect(valueAt(data, data.series.temp, 0, utcDate('2026-01-01'), 0)).toEqual([1.2, utc('2026-01-01')]);
    expect(valueAt(data, data.series.prcp, 0, utc('2026-01-01'), 0)).toEqual([40, utc('2026-01-01')]);
    expect(valueAt(data, data.series.temp, 0, utc('2026-11-01'), 0)).toEqual([6.5, utc('2026-11-01')]);
    expect(valueAt(data, data.series.prcp, 0, utc('2026-11-01'), 0)).toBeUndefined();
    expect(valueAt(data, data.series.temp, 0, utc('2026-06-01'), 0)).toBeUndefined();
  });
});

describe('monthly parameters', () => {
  it('offers the monthly columns and the anomalies', () => {
    expect(parametersFor('monthly').map((p) => p.id)).toEqual([
      'temp',
      'tmin',
      'tmax',
      'txmn',
      'txmx',
      'tanm',
      'prcp',
      'panm',
      'pres',
      'tsun'
    ]);
  });

  it('shows monthly sunshine in hours and precipitation on a larger scale', () => {
    const tsun = findParameter('tsun', 'monthly')!;
    expect([formatValue(tsun, 9000, 'metric'), tsun.unit.metric]).toEqual(['150', 'h']);
    expect(convert(tsun, tsun.max, 'metric')).toBe(400);
    expect(findParameter('prcp', 'monthly')!.max).toBe(200);
  });
});
