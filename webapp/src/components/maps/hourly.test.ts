import { describe, expect, it } from 'vitest';
import {
  HOURLY_START,
  dayRange,
  formatDate,
  formatHour,
  hourlyDate,
  hourlySelection,
  hourlySteps,
  parseDate,
  parseHour,
  rowRange,
  shiftDate,
  yearsOf,
  type RowGroupInfo
} from './hourly';
import { valueAt, buildObservations } from './observations';

const HOUR = 60 * 60 * 1000;
const DAY = 24 * HOUR;
const utc = (iso: string) => new Date(`${iso}Z`).getTime();

describe('dates', () => {
  it('parses valid YYYY-MM-DD dates only', () => {
    expect(parseDate('2026-03-01')).toBe(new Date(2026, 2, 1).getTime());
    expect(parseDate('2026-02-30')).toBeNull();
    expect(parseDate('2026-3-1')).toBeNull();
    expect(parseDate(['2026-03-01'])).toBeNull();
    expect(formatDate(new Date(2026, 2, 1, 15).getTime())).toBe('2026-03-01');
  });

  it('falls back to yesterday for missing or unavailable dates', () => {
    const now = new Date(2026, 11, 6, 10).getTime();
    expect(hourlyDate('2026-06-15', now)).toBe('2026-06-15');
    expect(hourlyDate('2026-12-06', now)).toBe('2026-12-06');
    expect(hourlyDate(undefined, now)).toBe('2026-12-05');
    expect(hourlyDate('2026-12-07', now)).toBe('2026-12-05');
    expect(hourlyDate('2025-12-31', now)).toBe('2026-12-05');
    // Never before the first available day
    expect(hourlyDate(undefined, new Date(2026, 0, 1, 10).getTime())).toBe('2026-01-01');
  });

  it('shifts dates across months and years', () => {
    expect(shiftDate('2026-03-01', -1)).toBe('2026-02-28');
    expect(shiftDate('2026-12-31', 1)).toBe('2027-01-01');
  });

  it('covers the local day', () => {
    const [from, to] = dayRange('2026-06-15');
    expect(from).toBe(new Date(2026, 5, 15).getTime());
    expect(to).toBe(new Date(2026, 5, 16).getTime());
  });

  it('lists the UTC years of a range from the first available year on', () => {
    expect(yearsOf(utc('2026-06-15T00:00:00'), utc('2026-06-16T00:00:00'))).toEqual([2026]);
    expect(yearsOf(utc('2025-12-31T23:00:00'), utc('2026-01-01T23:00:00'))).toEqual([2026]);
    expect(yearsOf(utc('2026-12-31T05:00:00'), utc('2027-01-01T05:00:00'))).toEqual([2026, 2027]);
  });
});

describe('rowRange', () => {
  const groups: RowGroupInfo[] = [0, 1, 2].map((day) => ({
    rows: 10,
    min: utc('2026-01-01T00:00:00') + day * DAY,
    max: utc('2026-01-01T23:00:00') + day * DAY
  }));

  it('spans the row groups that overlap the range', () => {
    expect(rowRange(groups, utc('2026-01-02T00:00:00'), utc('2026-01-03T00:00:00'))).toEqual([10, 20]);
    // A local day in UTC+1: 23:00 UTC to 23:00 UTC
    expect(rowRange(groups, utc('2026-01-01T23:00:00'), utc('2026-01-02T23:00:00'))).toEqual([0, 20]);
  });

  it('returns null if no row group overlaps', () => {
    expect(rowRange(groups, utc('2026-01-05T00:00:00'), utc('2026-01-06T00:00:00'))).toBeNull();
  });

  it('includes row groups without statistics', () => {
    const unknown = [{ rows: 5, min: null, max: null }, ...groups];
    expect(rowRange(unknown, utc('2026-01-05T00:00:00'), utc('2026-01-06T00:00:00'))).toEqual([0, 5]);
  });
});

describe('hourlySteps', () => {
  const from = utc('2026-06-15T00:00:00');
  const to = from + DAY;

  it('offers the hours of the day', () => {
    const steps = hourlySteps(from, to, to - HOUR);
    expect(steps).toHaveLength(24);
    expect(steps[0]).toBe(from);
    expect(steps[23]).toBe(to - HOUR);
  });

  it('stops at the newest data', () => {
    expect(hourlySteps(from, to, from + 5 * HOUR)).toHaveLength(6);
    expect(hourlySteps(from, to, null)).toEqual([]);
  });

  it('starts at full hours and not before the first available hour', () => {
    // UTC+5:30
    expect(hourlySteps(from - 5.5 * HOUR, to - 5.5 * HOUR, to)[0]).toBe(from - 5 * HOUR);
    expect(hourlySteps(HOURLY_START - HOUR, HOURLY_START + DAY - HOUR, HOURLY_START + DAY)[0]).toBe(HOURLY_START);
  });
});

describe('valueAt with hourly data', () => {
  it('only shows values of exactly the hour', () => {
    const time = utc('2026-06-15T12:00:00');
    const data = buildObservations(
      [['10637', time, null, 21.5]],
      ['temp'],
      [{ id: '10637', name: 'Frankfurt', country: 'DE', latitude: 50, longitude: 8.6 }]
    );
    expect(valueAt(data, data.series.temp, 0, time, 0)).toEqual([21.5, time]);
    expect(valueAt(data, data.series.temp, 0, time + HOUR, 0)).toBeUndefined();
    expect(valueAt(data, data.series.temp, 0, time + HOUR)).toEqual([21.5, time]);
  });
});

describe('hour in the URL', () => {
  it('formats and parses full UTC hours', () => {
    const time = utc('2026-12-02T14:00:00');
    expect(formatHour(time)).toBe('2026-12-02T14Z');
    expect(formatHour(time + 30 * 60 * 1000)).toBe('2026-12-02T14Z');
    expect(parseHour('2026-12-02T14Z')).toBe(time);
    expect(parseHour('2026-12-02T24Z')).toBeNull();
    expect(parseHour('2026-02-30T10Z')).toBeNull();
    expect(parseHour('2026-12-02T14:00Z')).toBeNull();
    expect(parseHour(undefined)).toBeNull();
  });

  it('selects the local day of the hour, else the date', () => {
    const now = utc('2026-12-06T10:00:00');
    const time = utc('2026-12-02T14:00:00');
    expect(hourlySelection({ time: '2026-12-02T14Z', date: '2026-11-01' }, now)).toEqual({
      date: formatDate(time),
      time
    });
    expect(hourlySelection({ date: '2026-11-01' }, now)).toEqual({ date: '2026-11-01', time: null });
    // Not available: in the future or before the first year
    expect(hourlySelection({ time: '2026-12-07T10Z' }, now).time).toBeNull();
    expect(hourlySelection({ time: '2025-06-01T10Z' }, now).time).toBeNull();
  });
});
