/**
 * Climate normals and monthly anomalies.
 *
 * The normals are the mean of each calendar month (NORMALS_COLUMNS: temperature, precipitation,
 * pressure, sunshine duration) per station, computed from the monthly bulk file itself (the same
 * data the map shows) over a reference period (default 1991–2020, set with
 * VITE_REFERENCE_PERIOD_START and VITE_REFERENCE_PERIOD_END). A station only has a normal for a
 * calendar month and parameter if it has values for it in at least MIN_COVERAGE of the period's
 * years (as in the WMO guidelines on the calculation of climate normals).
 *
 * The "normals" map mode shows them: one step per calendar month, as UTC midnight of the month's
 * first day in the period's first year (only the month is shown), then the year (ANNUAL: January
 * 1st of the following year). The URL names it as ?month=1–12 or ?month=year. The annual normals
 * are the mean (temperature, pressure) or sum (precipitation, sunshine) of the monthly ones, for
 * stations with all 12 months.
 *
 * The monthly data's anomalies: the deviation of a month from the station's normal
 * - tanm: temperature anomaly, temp − normal (°C)
 * - panm: precipitation anomaly, deviation from the normal in percent (prcp / normal − 1)
 *
 * Pure functions, so they run in the Web Worker (bulk.worker.ts) and in unit tests.
 */
import { MONTHLY_FIRST_YEAR } from './monthly';
import { NORMALS_COLUMNS } from './parameters';

export const DEFAULT_REFERENCE_PERIOD: ReferencePeriod = { start: 1991, end: 2020 };

/** Share of the reference period's years a calendar month needs values for */
export const MIN_COVERAGE = 0.8;

/**
 * Smallest normal precipitation (mm) a percentage is computed from: relative to (nearly) dry
 * months, any rain would be an extreme anomaly
 */
export const MIN_PRCP_NORMAL = 1;

export interface ReferencePeriod {
  /** First and last year (inclusive) */
  start: number;
  end: number;
}

const toYear = (value: unknown): number | null => {
  const year = typeof value === 'string' && /^\d{4}$/.test(value.trim()) ? Number(value) : NaN;
  return Number.isInteger(year) ? year : null;
};

/** Reference period from the environment; the default if either year is missing or invalid */
export function referencePeriod(
  env: { VITE_REFERENCE_PERIOD_START?: string; VITE_REFERENCE_PERIOD_END?: string } = import.meta.env
): ReferencePeriod {
  const start = toYear(env.VITE_REFERENCE_PERIOD_START);
  const end = toYear(env.VITE_REFERENCE_PERIOD_END);
  if (start === null || end === null || start > end || start < MONTHLY_FIRST_YEAR) return DEFAULT_REFERENCE_PERIOD;
  return { start, end };
}

/** Label of a reference period, e.g. "1991–2020" */
export const periodLabel = ({ start, end }: ReferencePeriod): string => `${start}–${end}`;

/** Steps of the normals map: the calendar months as UTC midnights of their first day in the period's first year */
export const normalsSteps = ({ start }: ReferencePeriod): number[] =>
  Array.from({ length: 13 }, (_, month) => Date.UTC(start, month, 1));

/** Index of the annual step (after the 12 calendar months) */
export const ANNUAL = 12;

/** The step of the annual normals */
export const isAnnual = (time: number, { start }: ReferencePeriod): boolean => time >= Date.UTC(start + 1, 0, 1);

/** Index of a step (0–11: calendar month, ANNUAL: the year) */
export const normalsIndex = (time: number, period: ReferencePeriod): number =>
  isAnnual(time, period) ? ANNUAL : new Date(time).getUTCMonth();

/** The normals map's range: the period's first year as [from, to) */
export const normalsRange = ({ start }: ReferencePeriod): [number, number] => [
  Date.UTC(start, 0, 1),
  Date.UTC(start + 1, 0, 1)
];

/**
 * Step from the URL: calendar month (0–11, ?month=1–12) or ANNUAL (?month=year); the current
 * month if missing or invalid
 */
export function normalsMonth(value: unknown, now = Date.now()): number {
  if (value === 'year') return ANNUAL;
  const month = typeof value === 'string' && /^\d{1,2}$/.test(value) ? Number(value) : NaN;
  return month >= 1 && month <= 12 ? month - 1 : new Date(now).getUTCMonth();
}

/** Step (calendar month 0–11 or ANNUAL) → URL (?month=1–12 or ?month=year) */
export const formatNormalsMonth = (month: number): string => (month === ANNUAL ? 'year' : String(month + 1));

/** How the annual normal of each column (NORMALS_COLUMNS) follows from the monthly ones */
const ANNUAL_AGGREGATION: Record<(typeof NORMALS_COLUMNS)[number], 'mean' | 'sum'> = {
  temp: 'mean',
  prcp: 'sum',
  pres: 'mean',
  tsun: 'sum'
};

/** Annual normal of a column (NORMALS_COLUMNS): NaN unless all 12 months have one */
export function annualNormal(normals: StationNormals, column: number): number {
  let sum = 0;
  for (let month = 0; month < 12; month++) {
    const value = normals[column * 12 + month];
    if (Number.isNaN(value)) return NaN;
    sum += value;
  }
  return ANNUAL_AGGREGATION[NORMALS_COLUMNS[column]] === 'sum' ? sum : sum / 12;
}

const COLUMNS = NORMALS_COLUMNS.length;
const TEMP = NORMALS_COLUMNS.indexOf('temp');
const PRCP = NORMALS_COLUMNS.indexOf('prcp');

/**
 * Normals of a station: per column of NORMALS_COLUMNS, the 12 calendar months
 * (index column × 12 + month), NaN if unknown
 */
export type StationNormals = Float32Array;

/** A station's normal of a column (NORMALS_COLUMNS) and calendar month (0–11), NaN if unknown */
export const normalOf = (normals: StationNormals, column: number, month: number): number =>
  normals[column * 12 + month];

/**
 * Sums up the values of the reference period, then computes the normals per station. Takes
 * rows in any order, so the period can be read in parts (e.g. a year at a time).
 */
export class NormalsAccumulator {
  /** Per station: sums per column and calendar month (as StationNormals), then their counts */
  private sums = new Map<string, Float64Array>();

  constructor(private period: ReferencePeriod) {}

  /**
   * A station's month (UTC midnight of its first day) with the values of NORMALS_COLUMNS;
   * months outside the period are ignored
   */
  add(station: string, time: number, values: unknown[]): void {
    const date = new Date(time);
    const year = date.getUTCFullYear();
    if (year < this.period.start || year > this.period.end) return;
    const month = date.getUTCMonth();
    let sum = this.sums.get(station);
    if (!sum) this.sums.set(station, (sum = new Float64Array(COLUMNS * 24)));
    for (let column = 0; column < COLUMNS; column++) {
      const value = values[column];
      if (typeof value !== 'number' || Number.isNaN(value)) continue;
      sum[column * 12 + month] += value;
      sum[(COLUMNS + column) * 12 + month]++;
    }
  }

  /** Normals of the stations that have at least one (column and calendar month with enough years) */
  normals(): Map<string, StationNormals> {
    const required = Math.ceil((this.period.end - this.period.start + 1) * MIN_COVERAGE);
    const size = COLUMNS * 12;
    const normals = new Map<string, StationNormals>();
    for (const [station, sum] of this.sums) {
      const normal = new Float32Array(size).fill(NaN);
      let any = false;
      for (let i = 0; i < size; i++) {
        if (sum[size + i] < required) continue;
        normal[i] = sum[i] / sum[size + i];
        any = true;
      }
      if (any) normals.set(station, normal);
    }
    return normals;
  }
}

const round = (value: number, digits: number) => Number(value.toFixed(digits));

const isValue = (value: unknown): value is number => typeof value === 'number' && !Number.isNaN(value);

/** Temperature anomaly (°C) of a station's month; null without a value or normal */
export function temperatureAnomaly(normals: StationNormals | undefined, time: number, temp: unknown): number | null {
  const normal = normals && normalOf(normals, TEMP, new Date(time).getUTCMonth());
  if (normal === undefined || Number.isNaN(normal) || !isValue(temp)) return null;
  return round(temp - normal, 2);
}

/** Precipitation anomaly (%) of a station's month; null without a value or (large enough) normal */
export function precipitationAnomaly(normals: StationNormals | undefined, time: number, prcp: unknown): number | null {
  const normal = normals && normalOf(normals, PRCP, new Date(time).getUTCMonth());
  if (normal === undefined || !(normal >= MIN_PRCP_NORMAL) || !isValue(prcp)) return null;
  return round((prcp / normal - 1) * 100, 1);
}
