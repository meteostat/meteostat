/**
 * What the charts and key figures of the webapp need on top of the Meteostat API, which provides
 * normals, anomalies, trends and the climate class: rows without gaps, ranks, decades and warming
 * stripes. Free of any framework, units are those of the data.
 */
import type { Parameter, Row, Series } from './meteostat';

export type Period = [start: number, end: number];

/** The current reference period of climate normals; the API falls back to earlier ones */
export const LATEST_PERIOD: Period = [1991, 2020];
export const isOlderPeriod = ({ end }: { end: number }): boolean => end < LATEST_PERIOD[1];

/** Parameters whose months add up to a year (all others are averaged) */
const TOTALS = new Set<Parameter>(['prcp', 'tsun']);
export const isTotal = (parameter: Parameter): boolean => TOTALS.has(parameter);

export const sum = (values: number[]): number => values.reduce((total, value) => total + value, 0);
export const mean = (values: number[]): number => sum(values) / values.length;
const isNumber = (value: unknown): value is number => typeof value === 'number' && Number.isFinite(value);

/** Total or mean of a year's twelve monthly values, null if any is missing */
export function annualValue(parameter: Parameter, months: Array<number | null | undefined>): number | null {
  if (months.length !== 12 || !months.every(isNumber)) return null;
  const values = months as number[];
  return isTotal(parameter) ? sum(values) : mean(values);
}

/** The twelve values of a parameter from the rows of climate normals */
export function normalValues(rows: Row[], parameter: Parameter): Array<number | null> {
  const values: Array<number | null> = Array(12).fill(null);
  for (const row of rows) values[Number(row.time) - 1] = row[parameter] ?? null;
  return values;
}

/* Months --------------------------------------------------------------------- */

export interface MonthValue {
  /** YYYY-MM */
  time: string;
  year: number;
  /** 1–12 */
  month: number;
  value: number;
}

/** The months which have a value, in order */
export function monthValues(rows: Row[], parameter: Parameter): MonthValue[] {
  return rows.flatMap((row) => {
    const value = row[parameter];
    if (!isNumber(value)) return [];
    return [{ time: row.time, year: Number(row.time.slice(0, 4)), month: Number(row.time.slice(5, 7)), value }];
  });
}

export interface MonthAnomaly extends Omit<MonthValue, 'value'> {
  value: number | null;
  normal: number | null;
  /** Difference from the normal */
  anomaly: number | null;
  /** Percentage of the normal */
  percent: number | null;
}

const nextMonth = (time: string): string => {
  const [year, month] = time.split('-').map(Number);
  return month === 12 ? `${year + 1}-01` : `${year}-${String(month + 1).padStart(2, '0')}`;
};

const monthBefore = (time: string, months: number): string => {
  const [year, month] = time.split('-').map(Number);
  const index = year * 12 + month - 1 - months;
  return `${Math.floor(index / 12)}-${String((index % 12) + 1).padStart(2, '0')}`;
};

/** The last `count` months up to `end` (YYYY-MM) compared with the normals, with gaps as null */
export function recentMonths(
  { data, meta }: Pick<Series, 'data' | 'meta'>,
  parameter: Parameter,
  end: string,
  count = 12
): MonthAnomaly[] {
  const byTime = new Map(data.map((row) => [row.time, row]));
  const result: MonthAnomaly[] = [];
  for (let time = monthBefore(end, count - 1); time <= end; time = nextMonth(time)) {
    const row = byTime.get(time);
    const value = row?.[parameter] ?? null;
    const month = Number(time.slice(5, 7));
    const normal = meta.normals?.[parameter]?.[month - 1] ?? null;
    result.push({
      time,
      year: Number(time.slice(0, 4)),
      month,
      value,
      normal,
      anomaly: row?.anomalies?.[parameter] ?? null,
      percent: value !== null && normal !== null && normal > 0 ? (value / normal) * 100 : null
    });
  }
  return result;
}

/** The latest complete calendar month (YYYY-MM) */
export function lastCompleteMonth(today = new Date()): string {
  return monthBefore(`${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}`, 1);
}

/* Ranks ---------------------------------------------------------------------- */

export interface Rank {
  /** Position from the highest value (1: record high) */
  fromTop: number;
  /** Position from the lowest value (1: record low) */
  fromBottom: number;
  count: number;
  /** First year of the comparison */
  since: number;
}

/** A rank among fewer years says little */
const MIN_RANK_YEARS = 20;

/** Rank of a year's value among all years; null for short records */
export function rankOf(values: Array<{ year: number; value: number }>, year: number): Rank | null {
  const own = values.find((v) => v.year === year);
  if (!own || values.length < MIN_RANK_YEARS) return null;
  return {
    fromTop: values.filter((v) => v.value > own.value).length + 1,
    fromBottom: values.filter((v) => v.value < own.value).length + 1,
    count: values.length,
    since: Math.min(...values.map((v) => v.year))
  };
}

/** For each calendar month: how many years of a period have a value */
export function yearsPerMonth(rows: Row[], parameter: Parameter, [start, end]: Period): number[] {
  const years = Array<number>(12).fill(0);
  for (const row of rows) {
    const [year, month] = String(row.time).split('-').map(Number);
    if (year >= start && year <= end && isNumber(row[parameter])) years[month - 1]++;
  }
  return years;
}

/* Years ---------------------------------------------------------------------- */

export interface YearValue {
  year: number;
  value: number | null;
}

/** Annual values of a parameter without gaps in the years (missing: null), from the first to the last value */
export function yearValues(rows: Row[], parameter: Parameter): YearValue[] {
  const values = new Map<number, number>();
  for (const row of rows) if (isNumber(row[parameter])) values.set(Number(row.time), row[parameter] as number);
  if (!values.size) return [];
  const years = [...values.keys()];
  const first = Math.min(...years);
  return Array.from({ length: Math.max(...years) - first + 1 }, (_, i) => ({
    year: first + i,
    value: values.get(first + i) ?? null
  }));
}

export const known = (
  values: YearValue[],
  [start, end]: Period = [-Infinity, Infinity]
): Array<{ year: number; value: number }> =>
  values.filter((v): v is { year: number; value: number } => v.value !== null && v.year >= start && v.year <= end);

/**
 * Without a few isolated years long before the actual record: starts where at least half of the
 * following 20 years have a value. Records without such a period stay as they are.
 */
export function trimIsolated(values: YearValue[]): YearValue[] {
  const start = values.findIndex((v, i) => {
    if (v.value === null) return false;
    const window = values.slice(i, i + 20);
    return window.length === 20 && known(window).length >= 10;
  });
  return start < 0 ? values : values.slice(start);
}

/** Share of years a period needs to have to count as covered */
const COVERAGE = 0.8;

export function covers(values: YearValue[], period: Period): boolean {
  return known(values, period).length >= COVERAGE * (period[1] - period[0] + 1);
}

/** Reference period for changes: 1961–1990 as in the warming stripes, else the earliest later one with data */
export function baselinePeriod(values: YearValue[]): Period | null {
  const candidates: Period[] = [
    [1961, 1990],
    [1971, 2000],
    [1981, 2010],
    [1991, 2020]
  ];
  return candidates.find((period) => covers(values, period)) ?? null;
}

export interface Change {
  baseline: Period;
  baselineMean: number;
  recent: Period;
  recentMean: number;
  change: number;
}

/** The last ten years compared with the reference period; null without enough data or if they overlap */
export function recentChange(values: YearValue[], baseline = baselinePeriod(values)): Change | null {
  const last = values.at(-1)?.year;
  if (!baseline || last === undefined) return null;
  const recent: Period = [last - 9, last];
  if (recent[0] <= baseline[1] || !covers(values, recent)) return null;
  const baselineMean = mean(known(values, baseline).map((v) => v.value));
  const recentMean = mean(known(values, recent).map((v) => v.value));
  return { baseline, baselineMean, recent, recentMean, change: recentMean - baselineMean };
}

/** Centered moving average over `window` years; null where fewer than 70 % of them have a value */
export function movingAverage(values: YearValue[], window = 11): Array<number | null> {
  const half = Math.floor(window / 2);
  return values.map((_, i) => {
    const slice = known(values.slice(Math.max(0, i - half), i + half + 1));
    return slice.length >= window * 0.7 ? mean(slice.map((v) => v.value)) : null;
  });
}

export interface Decade {
  start: number;
  value: number | null;
  /** Years with a value */
  years: number;
  /** Whether the decade isn't over yet */
  ongoing: boolean;
}

/** Averages of the calendar decades (1990–1999, …) with at least seven years (ongoing decades: three) */
/** `lastYear`: the last year which is over, also if the values end before */
export function decades(values: YearValue[], lastYear = new Date().getFullYear() - 1): Decade[] {
  if (!values.length) return [];
  const result: Decade[] = [];
  for (let start = Math.floor(values[0].year / 10) * 10; start <= values[values.length - 1].year; start += 10) {
    const years = known(values, [start, start + 9]);
    const ongoing = start + 9 > lastYear;
    result.push({
      start,
      value: years.length >= (ongoing ? 3 : 7) ? mean(years.map((v) => v.value)) : null,
      years: years.length,
      ongoing
    });
  }
  while (result.length && result[0].value === null) result.shift();
  while (result.length && result[result.length - 1].value === null) result.pop();
  return result;
}

/** Mean of each calendar month within a period; null for months with less than 80 % of the years */
export function monthlyMeans(rows: Row[], parameter: Parameter, period: Period): Array<number | null> {
  const values = monthValues(rows, parameter).filter((m) => m.year >= period[0] && m.year <= period[1]);
  return Array.from({ length: 12 }, (_, i) => {
    const month = values.filter((m) => m.month === i + 1);
    return month.length >= COVERAGE * (period[1] - period[0] + 1) ? mean(month.map((m) => m.value)) : null;
  });
}

/* Warming stripes ------------------------------------------------------------ */

/** 16-step diverging palette (ColorBrewer Blues/Reds), cold to warm */
export const STRIPES_PALETTE = [
  '#08306b',
  '#08519c',
  '#2171b5',
  '#4292c6',
  '#6baed6',
  '#9ecae1',
  '#c6dbef',
  '#deebf7',
  '#fee0d2',
  '#fcbba1',
  '#fc9272',
  '#fb6a4a',
  '#ef3b2c',
  '#cb181d',
  '#a50f15',
  '#67000d'
];
export const STRIPES_NO_DATA = '#e4e8ee';

export interface Stripe extends YearValue {
  color: string;
  /** Difference from the average of the reference period */
  anomaly: number | null;
}

/**
 * Warming stripes (after Ed Hawkins' #ShowYourStripes): one colour per year. The scale spans
 * ±2.6 standard deviations of the reference period around its average, as in the original.
 */
export function warmingStripes(values: YearValue[], baseline: Period): Stripe[] {
  const reference = known(values, baseline).map((v) => v.value);
  if (!reference.length) return [];
  const average = mean(reference);
  const range = 2.6 * Math.sqrt(mean(reference.map((v) => (v - average) ** 2))) || 1;
  return values.map(({ year, value }) => {
    if (value === null) return { year, value, anomaly: null, color: STRIPES_NO_DATA };
    const position = ((value - average) / range + 1) / 2;
    const step = Math.floor(position * STRIPES_PALETTE.length);
    const color = STRIPES_PALETTE[Math.min(STRIPES_PALETTE.length - 1, Math.max(0, step))];
    return { year, value, anomaly: value - average, color };
  });
}
