import { describe, expect, it } from 'vitest';
import { DAY, dailyDate, dailySteps, firstDailyDate, formatUtcDate, lastDailyDate, monthRange, utcDate } from './daily';
import { buildObservations, valueAt, type ObservationRow } from './observations';
import { yearsOf } from './hourly';
import { findParameter, parametersFor, colorOf, convert, formatValue } from './parameters';

const utc = (iso: string) => new Date(`${iso}T00:00:00Z`).getTime();

describe('daily dates', () => {
  const now = new Date(2026, 11, 7, 10).getTime();

  it('offers dates from the first year up to yesterday', () => {
    expect(firstDailyDate()).toBe('2026-01-01');
    expect(lastDailyDate(now)).toBe('2026-12-06');
    expect(lastDailyDate(new Date(2026, 0, 1, 10).getTime())).toBe('2026-01-01');
  });

  it('falls back to yesterday for missing or unavailable dates', () => {
    expect(dailyDate('2026-06-15', now)).toBe('2026-06-15');
    expect(dailyDate('2026-12-06', now)).toBe('2026-12-06');
    expect(dailyDate('2026-12-07', now)).toBe('2026-12-06');
    expect(dailyDate('2025-12-31', now)).toBe('2026-12-06');
    expect(dailyDate('2026-02-30', now)).toBe('2026-12-06');
    expect(dailyDate(undefined, now)).toBe('2026-12-06');
  });

  it('converts dates to UTC midnight and back', () => {
    expect(utcDate('2026-03-29')).toBe(utc('2026-03-29'));
    expect(formatUtcDate(utc('2026-03-29'))).toBe('2026-03-29');
  });

  it('covers the month of a date', () => {
    expect(monthRange('2026-02-14')).toEqual([utc('2026-02-01'), utc('2026-03-01')]);
    expect(monthRange('2026-12-31')).toEqual([utc('2026-12-01'), utc('2027-01-01')]);
  });

  it('reads the years of a month from the first available year on', () => {
    expect(yearsOf(...monthRange('2026-12-31'), 2026)).toEqual([2026]);
    expect(yearsOf(utc('2025-12-01'), utc('2026-01-01'), 2026)).toEqual([]);
  });
});

describe('dailySteps', () => {
  const [from, to] = monthRange('2026-11-10');

  it('lists the days of the month', () => {
    const steps = dailySteps(from, to, utc('2026-11-30'));
    expect(steps).toHaveLength(30);
    expect(steps[0]).toBe(utc('2026-11-01'));
    expect(steps[29]).toBe(utc('2026-11-30'));
  });

  it('ends with the newest date with data', () => {
    expect(dailySteps(from, to, utc('2026-11-05'))).toEqual([0, 1, 2, 3, 4].map((day) => from + day * DAY));
    expect(dailySteps(from, to, null)).toEqual([]);
  });
});

describe('daily series', () => {
  it('stores the dates of a month and finds values only at their date', () => {
    const rows: ObservationRow[] = [
      ['10637', new Date(utc('2026-11-01')), null, 4.2, 1.1],
      ['10637', new Date(utc('2026-11-30')), null, 2.5, null]
    ];
    const stations = [{ id: '10637', name: 'Frankfurt', country: 'DE', latitude: 50.05, longitude: 8.6 }];
    const data = buildObservations(rows, ['temp', 'tmin'], stations);
    expect(valueAt(data, data.series.temp, 0, utc('2026-11-01'), 0)).toEqual([4.2, utc('2026-11-01')]);
    expect(valueAt(data, data.series.temp, 0, utc('2026-11-30'), 0)).toEqual([2.5, utc('2026-11-30')]);
    expect(valueAt(data, data.series.tmin, 0, utc('2026-11-30'), 0)).toBeUndefined();
    expect(valueAt(data, data.series.temp, 0, utc('2026-11-15'), 0)).toBeUndefined();
    // No wind direction in the daily data
    expect(valueAt(data, data.series.wdir, 0, utc('2026-11-01'), 0)).toBeUndefined();
  });
});

describe('daily parameters', () => {
  it('offers the daily columns', () => {
    expect(parametersFor('daily').map((p) => p.id)).toEqual([
      'temp',
      'tmin',
      'tmax',
      'rhum',
      'prcp',
      'snwd',
      'wspd',
      'wpgt',
      'pres',
      'cldc',
      'tsun'
    ]);
  });

  it('shows daily sunshine in hours, hourly sunshine in minutes', () => {
    const hourly = findParameter('tsun', 'hourly')!;
    const daily = findParameter('tsun', 'daily')!;
    expect([formatValue(hourly, 45, 'metric'), hourly.unit.metric]).toEqual(['45', 'min']);
    expect([formatValue(daily, 546, 'imperial'), daily.unit.imperial]).toEqual(['9.1', 'h']);
    expect(convert(daily, daily.max, 'metric')).toBe(12);
    // No sunshine: the zero color
    expect(colorOf(daily, 0)).toBe('#dee2e6');
    expect(colorOf(daily, 60)).not.toBe(colorOf(hourly, 60));
  });

  it('uses a larger precipitation scale for daily totals', () => {
    const hourly = findParameter('prcp', 'hourly')!;
    const daily = findParameter('prcp', 'daily')!;
    expect(hourly.max).toBe(10);
    expect(daily.max).toBe(40);
    expect(parametersFor('daily').find((p) => p.id === 'prcp')?.max).toBe(40);
    // 10 mm: the top of the hourly scale, but not of the daily one
    expect(colorOf(hourly, 10)).not.toBe(colorOf(daily, 10));
  });
});
