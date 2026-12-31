import { describe, expect, it } from 'vitest';
import { coverage, dayNumber, granularityOf, inventoryRange, isMerged, isModel, providersOf } from './inventory';

describe('inventoryRange', () => {
  const row = (provider: string, start: string, end: string) => ({
    provider,
    parameter: 'temp',
    start,
    end,
    completeness: 90
  });
  const rows = [
    row('hourly', '2026-01-01', '2027-01-06'),
    row('isd_lite', '1949-01-01', '2025-07-21'),
    row('dwd_poi', '2018-01-27', '2026-12-27'),
    row('ghcnd', '1934-05-02', '2026-10-31'),
    row('monthly', '1934-05-01', '2026-11-01'),
    row('dwd_mosmix', '2018-01-28', '2027-01-06')
  ];

  it('covers the measurements of all providers', () => {
    expect(inventoryRange(rows, 'hourly')).toEqual({ start: '1949-01-01', end: '2026-12-27' });
    expect(inventoryRange(rows, 'daily')).toEqual({ start: '1934-05-02', end: '2026-12-27' });
    expect(inventoryRange(rows, 'monthly')).toEqual({ start: '1934-05-02', end: '2026-11-01' });
  });

  it('ignores forecasts', () => {
    const forecasts = rows.filter(({ provider }) => ['hourly', 'monthly', 'dwd_mosmix'].includes(provider));
    for (const granularity of ['hourly', 'daily', 'monthly'] as const) {
      expect(inventoryRange(forecasts, granularity)).toBeNull();
    }
  });
});

describe('providers', () => {
  it('tells measurements from models and merged data sets', () => {
    const ids = ['dwd_poi', 'ghcnd', 'climat', 'dwd_mosmix', 'metno_forecast', 'era5', 'hourly', 'daily_derived'];
    expect(ids.filter(isModel)).toEqual(['dwd_mosmix', 'metno_forecast', 'era5']);
    expect(ids.filter(isMerged)).toEqual(['hourly', 'daily_derived']);
    expect(['isd_lite', 'ghcnd', 'climat', 'new'].map(granularityOf)).toEqual(['hourly', 'daily', 'monthly', 'hourly']);
    // Providers added later are measurements until the metadata is updated
    expect([isModel('new'), isMerged('new')]).toEqual([false, false]);
  });
});

describe('coverage', () => {
  const row = (start: string, end: string, completeness: number) => ({
    provider: 'isd_lite',
    parameter: 'temp',
    start,
    end,
    completeness
  });

  it('takes the best source at each time and leaves out gaps', () => {
    const result = coverage([
      row('1950-01-01', '1999-12-31', 50),
      row('1980-01-01', '1989-12-31', 100),
      row('2010-01-01', '2010-01-01', 80)
    ]);
    expect(result).toEqual([
      { from: dayNumber('1950-01-01'), to: dayNumber('1980-01-01'), completeness: 50 },
      { from: dayNumber('1980-01-01'), to: dayNumber('1990-01-01'), completeness: 100 },
      { from: dayNumber('1990-01-01'), to: dayNumber('2000-01-01'), completeness: 50 },
      { from: dayNumber('2010-01-01'), to: dayNumber('2010-01-02'), completeness: 80 }
    ]);
  });

  it('joins sources which follow each other', () => {
    expect(coverage([row('2000-01-01', '2000-12-31', 90), row('2001-01-01', '2001-12-31', 90)])).toHaveLength(1);
    expect(coverage([])).toEqual([]);
  });
});

describe('providersOf', () => {
  it('lists every provider once, models last', () => {
    expect(providersOf(['metno_forecast dwd_hourly dwd_mosmix', 'dwd_hourly dwd_poi'])).toEqual([
      'dwd_hourly',
      'dwd_poi',
      'metno_forecast',
      'dwd_mosmix'
    ]);
    expect(providersOf([null, undefined, ''])).toEqual([]);
  });
});
