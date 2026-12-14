import { describe, expect, it } from 'vitest';
import {
  ANNUAL,
  annualNormal,
  DEFAULT_REFERENCE_PERIOD,
  isAnnual,
  normalsIndex,
  formatNormalsMonth,
  NormalsAccumulator,
  normalOf,
  normalsMonth,
  normalsRange,
  normalsSteps,
  periodLabel,
  precipitationAnomaly,
  referencePeriod,
  temperatureAnomaly
} from './normals';
import { findParameter, formatValue, legendTicks, parametersFor } from './parameters';

const month = (year: number, month: number) => Date.UTC(year, month - 1, 1);

describe('referencePeriod', () => {
  it('reads the first and last year from the environment', () => {
    expect(referencePeriod({ VITE_REFERENCE_PERIOD_START: '1961', VITE_REFERENCE_PERIOD_END: '1990' })).toEqual({
      start: 1961,
      end: 1990
    });
  });

  it('falls back to 1991–2020 for missing or invalid years', () => {
    expect(DEFAULT_REFERENCE_PERIOD).toEqual({ start: 1991, end: 2020 });
    for (const env of [
      {},
      { VITE_REFERENCE_PERIOD_START: '1991' },
      { VITE_REFERENCE_PERIOD_START: '2020', VITE_REFERENCE_PERIOD_END: '1991' },
      { VITE_REFERENCE_PERIOD_START: '91', VITE_REFERENCE_PERIOD_END: '2020' },
      { VITE_REFERENCE_PERIOD_START: '1800', VITE_REFERENCE_PERIOD_END: '1830' }
    ]) {
      expect(referencePeriod(env)).toEqual(DEFAULT_REFERENCE_PERIOD);
    }
  });

  it('labels the period', () => {
    expect(periodLabel({ start: 1991, end: 2020 })).toBe('1991–2020');
  });
});

describe('NormalsAccumulator', () => {
  const period = { start: 1991, end: 2000 };

  it('averages each calendar month over the period', () => {
    const sums = new NormalsAccumulator(period);
    for (let year = 1991; year <= 2000; year++) {
      // temp, prcp, pres, tsun
      sums.add('A', month(year, 1), [year % 2 ? -2 : 0, 40, 1015, 3000]);
      sums.add('A', month(year, 7), [20, year % 2 ? 60 : 80, null, 15000]);
    }
    // Outside the period: ignored
    sums.add('A', month(1990, 1), [100, 1000, 900, 0]);
    sums.add('A', month(2001, 1), [100, 1000, 900, 0]);
    const normals = sums.normals().get('A')!;
    expect(normalOf(normals, 0, 0)).toBeCloseTo(-1);
    expect(normalOf(normals, 0, 6)).toBeCloseTo(20);
    expect(normalOf(normals, 1, 0)).toBeCloseTo(40);
    expect(normalOf(normals, 1, 6)).toBeCloseTo(70);
    expect(normalOf(normals, 2, 0)).toBeCloseTo(1015);
    expect(normalOf(normals, 2, 6)).toBeNaN();
    expect(normalOf(normals, 3, 6)).toBeCloseTo(15000);
    // No data for February
    expect(normalOf(normals, 0, 1)).toBeNaN();
  });

  it('requires values in 80 % of the years, per calendar month and parameter', () => {
    const sums = new NormalsAccumulator(period);
    for (let year = 1991; year <= 1998; year++) sums.add('A', month(year, 3), [5, year <= 1997 ? 10 : null]);
    for (let year = 1991; year <= 1997; year++) sums.add('B', month(year, 3), [5, 10]);
    const normals = sums.normals();
    // 8 of 10 years of temperature, 7 of precipitation
    expect(normalOf(normals.get('A')!, 0, 2)).toBeCloseTo(5);
    expect(normalOf(normals.get('A')!, 1, 2)).toBeNaN();
    // Not a single month with enough years: no normals at all
    expect(normals.has('B')).toBe(false);
  });
});

describe('anomalies', () => {
  const normals = new Float32Array(48).fill(NaN);
  normals[10] = 6.5; // November temperature
  normals[22] = 50; // November precipitation
  normals[23] = 0.5; // December precipitation: too dry for a percentage

  it('computes the temperature deviation', () => {
    expect(temperatureAnomaly(normals, month(2026, 11), 8)).toBe(1.5);
    expect(temperatureAnomaly(normals, month(2026, 11), null)).toBeNull();
    expect(temperatureAnomaly(normals, month(2026, 12), 1)).toBeNull();
    expect(temperatureAnomaly(undefined, month(2026, 11), 8)).toBeNull();
  });

  it('computes the precipitation deviation in percent', () => {
    expect(precipitationAnomaly(normals, month(2026, 11), 75)).toBe(50);
    expect(precipitationAnomaly(normals, month(2026, 11), 0)).toBe(-100);
    expect(precipitationAnomaly(normals, month(2026, 12), 5)).toBeNull();
    expect(precipitationAnomaly(normals, month(2026, 10), 5)).toBeNull();
  });
});

describe('anomaly parameters', () => {
  it('are only offered for monthly data', () => {
    expect(parametersFor('monthly').map((p) => p.id)).toEqual(expect.arrayContaining(['tanm', 'panm']));
    for (const mode of ['observations', 'hourly', 'daily'] as const) {
      expect(parametersFor(mode).some((p) => p.anomaly)).toBe(false);
    }
  });

  it('show signed values; temperature differences convert without an offset', () => {
    const tanm = findParameter('tanm', 'monthly')!;
    expect(formatValue(tanm, 1.5, 'metric', 'en')).toBe('+1.5');
    expect(formatValue(tanm, -1.5, 'metric', 'en')).toBe('-1.5');
    expect(formatValue(tanm, 0, 'metric', 'en')).toBe('0.0');
    expect(formatValue(tanm, 1, 'imperial', 'en')).toBe('+1.8');
    const panm = findParameter('panm', 'monthly')!;
    expect(formatValue(panm, 23.4, 'metric', 'en')).toBe('+23');
    expect(legendTicks(panm, 'metric', 'en').map((tick) => tick.label)).toEqual(['-100', '-50', '0', '+50', '+100']);
  });
});

describe('normals map', () => {
  const period = { start: 1991, end: 2020 };

  it('has a step per calendar month in the first year of the period, then the year', () => {
    const steps = normalsSteps(period);
    expect(steps).toHaveLength(13);
    expect(steps[0]).toBe(month(1991, 1));
    expect(steps[11]).toBe(month(1991, 12));
    expect(steps[ANNUAL]).toBe(month(1992, 1));
    expect(steps.map((time) => isAnnual(time, period))).toEqual([...Array(12).fill(false), true]);
    expect(steps.map((time) => normalsIndex(time, period))).toEqual([...Array(13).keys()]);
    expect(normalsRange(period)).toEqual([month(1991, 1), month(1992, 1)]);
  });

  it('reads the calendar month from the URL, else the current one', () => {
    const now = Date.UTC(2026, 11, 14);
    expect(normalsMonth('9', now)).toBe(8);
    expect(normalsMonth('12', now)).toBe(11);
    for (const value of [undefined, '0', '13', 'x', '1.5']) expect(normalsMonth(value, now)).toBe(11);
    expect(formatNormalsMonth(8)).toBe('9');
    expect(normalsMonth('year', now)).toBe(ANNUAL);
    expect(formatNormalsMonth(ANNUAL)).toBe('year');
  });

  it('aggregates the annual normals: means of temperature and pressure, sums of precipitation and sunshine', () => {
    // temp, prcp, pres, tsun: months 1–12
    const normals = new Float32Array(48);
    for (let m = 0; m < 12; m++) {
      normals[m] = m; // temp
      normals[12 + m] = 50; // prcp
      normals[24 + m] = 1010 + m; // pres
      normals[36 + m] = 6000; // tsun (100 h)
    }
    expect(annualNormal(normals, 0)).toBeCloseTo(5.5);
    expect(annualNormal(normals, 1)).toBeCloseTo(600);
    expect(annualNormal(normals, 2)).toBeCloseTo(1015.5);
    expect(annualNormal(normals, 3)).toBeCloseTo(72000);
    // A month missing: no annual normal
    normals[12 + 5] = NaN;
    expect(annualNormal(normals, 1)).toBeNaN();
  });

  it('shows annual totals on larger scales', () => {
    expect(findParameter('prcp', 'annual')!.max).toBe(3000);
    const tsun = findParameter('tsun', 'annual')!;
    expect([formatValue(tsun, 120000, 'metric'), tsun.unit.metric]).toEqual(['2,000', 'h']);
    expect(parametersFor('normals', 'annual').map((p) => p.id)).toEqual(['temp', 'prcp', 'pres', 'tsun']);
  });

  it('offers temperature, precipitation, pressure and sunshine on the monthly scales', () => {
    expect(parametersFor('normals').map((p) => p.id)).toEqual(['temp', 'prcp', 'pres', 'tsun']);
    expect(findParameter('prcp', 'normals')!.max).toBe(200);
    expect(formatValue(findParameter('tsun', 'normals')!, 9000, 'metric')).toBe('150');
  });
});
