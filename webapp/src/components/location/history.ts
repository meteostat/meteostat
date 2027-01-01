/** Date ranges, resolutions and rows of the history (framework-free) */
import {
  addDays,
  addMonths,
  addYears,
  differenceInCalendarDays,
  differenceInCalendarMonths,
  endOfMonth,
  format,
  isFirstDayOfMonth,
  isLastDayOfMonth,
  isValid,
  parseISO,
  startOfMonth,
  subDays,
  subMonths,
  subYears
} from 'date-fns';
import { isTotal, mean, sum } from '~/utils/climate';
import type { Normals, Parameter, Row } from '~/utils/meteostat';

export type Resolution = 'hourly' | 'daily' | 'monthly' | 'annual';
export const RESOLUTIONS: Resolution[] = ['hourly', 'daily', 'monthly', 'annual'];

/** First and last day (local dates) */
export interface DateRange {
  start: Date;
  end: Date;
}

export const isoDate = (date: Date): string => format(date, 'yyyy-MM-dd');
export const rangeDays = ({ start, end }: DateRange): number => differenceInCalendarDays(end, start) + 1;
export const sameRange = (a: DateRange, b: DateRange): boolean =>
  isoDate(a.start) === isoDate(b.start) && isoDate(a.end) === isoDate(b.end);

/** Date range of the URL (?t=2026-01-01/2026-01-31), null if it isn't valid */
export function parseRange(value: unknown): DateRange | null {
  if (typeof value !== 'string') return null;
  const match = value.match(/^(\d{4}-\d{2}-\d{2})(?:\/(\d{4}-\d{2}-\d{2}))?$/);
  if (!match) return null;
  const [start, end] = [parseISO(match[1]), parseISO(match[2] ?? match[1])];
  if (!isValid(start) || !isValid(end)) return null;
  return start <= end ? { start, end } : { start: end, end: start };
}
export const rangeQuery = ({ start, end }: DateRange): string => `${isoDate(start)}/${isoDate(end)}`;

/* Resolution ------------------------------------------------------------------ */

/** Years of the range which are over: only these have annual values */
export function completeYears({ start, end }: DateRange, today = new Date()): number[] {
  const last = Math.min(end.getFullYear(), today.getFullYear() - 1);
  return Array.from({ length: Math.max(0, last - start.getFullYear() + 1) }, (_, i) => start.getFullYear() + i);
}

/** Limits of the Meteostat API, and at least a few points per chart */
export function isAllowed(resolution: Resolution, range: DateRange, today = new Date()): boolean {
  const days = rangeDays(range);
  if (resolution === 'hourly') return days <= 30;
  if (resolution === 'daily') return days >= 3 && days <= 3660;
  if (resolution === 'monthly') return differenceInCalendarMonths(range.end, range.start) >= 2;
  return completeYears(range, today).length >= 3;
}

/** Detailed, but still readable */
export function autoResolution(range: DateRange): Resolution {
  const days = rangeDays(range);
  if (days <= 12) return 'hourly';
  if (days <= 1100) return 'daily';
  return completeYears(range).length < 30 ? 'monthly' : 'annual';
}

export const resolutionOf = (value: unknown, range: DateRange): Resolution =>
  RESOLUTIONS.includes(value as Resolution) && isAllowed(value as Resolution, range)
    ? (value as Resolution)
    : autoResolution(range);

/** Characters which fit into the field on phones */
const SHORT_LABEL = 20;

/** As exact as the resolution: days, months or years; `short`: in numbers, if it's too long otherwise */
export function rangeLabel(range: DateRange, resolution: Resolution, locale: string, short = false): string {
  if (resolution === 'annual') {
    const years = completeYears(range);
    return `${years[0]} – ${years.at(-1)}`;
  }
  const months = resolution === 'monthly' && wholeMonths(range);
  const print = (options: Intl.DateTimeFormatOptions) =>
    new Intl.DateTimeFormat(locale, options).formatRange(range.start, range.end);
  const label = print(months ? { month: 'short', year: 'numeric' } : { dateStyle: 'medium' });
  if (!short || label.length <= SHORT_LABEL) return label;
  return print(months ? { month: 'numeric', year: 'numeric' } : { day: 'numeric', month: 'numeric', year: '2-digit' });
}

export const wholeMonths = ({ start, end }: DateRange): boolean => isFirstDayOfMonth(start) && isLastDayOfMonth(end);

/**
 * Period shown by default: the last 7 days, 365 days, 36 months or 30 years, which are over. If the
 * data end before that (`last`), the same length up to the last data.
 */
export function defaultRange(resolution: Resolution, last: Date | null, today = new Date()): DateRange {
  const until = (end: Date): DateRange => {
    if (resolution === 'hourly') return { start: subDays(end, 6), end };
    if (resolution === 'daily') return { start: subDays(end, 364), end };
    if (resolution === 'monthly') return { start: startOfMonth(subMonths(end, 35)), end: endOfMonth(end) };
    return { start: new Date(end.getFullYear() - 29, 0, 1), end: new Date(end.getFullYear(), 11, 31) };
  };
  const day = parseISO(isoDate(today));
  const rolling = until(
    resolution === 'annual' ? subYears(day, 1) : resolution === 'monthly' ? subMonths(day, 1) : subDays(day, 1)
  );
  return last && last < rolling.start ? until(last) : rolling;
}

/**
 * The previous (-1) or next (1) period: calendar months and years stay such. Not for hourly data,
 * which is limited to 30 days.
 */
export function shiftRange(range: DateRange, direction: 1 | -1, resolution: Resolution): DateRange {
  const { start, end } = range;
  if (resolution !== 'hourly' && wholeMonths(range)) {
    const months = differenceInCalendarMonths(end, start) + 1;
    if (months % 12 === 0) {
      const years = (months / 12) * direction;
      return { start: addYears(start, years), end: endOfMonth(addYears(end, years)) };
    }
    return { start: addMonths(start, months * direction), end: endOfMonth(addMonths(end, months * direction)) };
  }
  const days = rangeDays(range) * direction;
  return { start: addDays(start, days), end: addDays(end, days) };
}

/** Days with forecasts */
export const FORECAST_DAYS = 7;

/** The next period, as long as it has data: null without a complete month or enough complete years */
export function nextRange(range: DateRange, resolution: Resolution, today = new Date()): DateRange | null {
  const next = shiftRange(range, 1, resolution);
  const last = addDays(today, FORECAST_DAYS);
  if (next.start > last || !isAllowed(resolution, next, today)) return null;
  if (resolution === 'monthly' && next.start >= startOfMonth(today)) return null;
  // A long period would mostly be empty
  if (resolution === 'daily' && rangeDays(next) > 31 && next.end > last) {
    return { start: next.start, end: parseISO(isoDate(last)) };
  }
  return next;
}

/* Rows ------------------------------------------------------------------------- */

/** Hourly times are local with an offset (2026-07-01T14:00:00+02:00): only the local time is shown */
const label = (time: string, resolution: Resolution) => (resolution === 'hourly' ? time.slice(0, 16) : time);
const offset = (time: string) => time.slice(19);

/**
 * Rows for each hour, day, month or year of the range: the API leaves out those without any data.
 * Hours skipped or repeated when the clocks change stay as they are. Hours are compared without the
 * minutes: some time zones are off by half an hour, and a few have changed that.
 */
export function fillGaps(rows: Row[], resolution: Resolution, range: DateRange): Row[] {
  if (!rows.length) return [];
  const keyOf = (time: string) => (resolution === 'hourly' ? time.slice(0, 13) : time);
  const byTime = new Map<string, Row[]>();
  for (const row of rows) {
    const key = keyOf(row.time);
    byTime.set(key, [...(byTime.get(key) ?? []), { ...row, time: label(row.time, resolution) }]);
  }
  const offsets = new Map(rows.map((row) => [keyOf(row.time), offset(row.time)]));
  const columns = [...new Set(rows.flatMap((row) => Object.keys(row)))].filter((key) => key !== 'time');
  const empty = Object.fromEntries(columns.map((key) => [key, null]));

  const times: string[] = [];
  if (resolution === 'annual') times.push(...completeYears(range).map(String));
  else if (resolution === 'monthly') {
    for (let d = new Date(range.start.getFullYear(), range.start.getMonth(), 1); d <= range.end; d = addMonths(d, 1)) {
      times.push(format(d, 'yyyy-MM'));
    }
  } else {
    // In UTC, so that the browser's own time zone doesn't matter
    const first = Date.parse(`${isoDate(range.start)}T00:00:00Z`);
    const steps = rangeDays(range) * (resolution === 'hourly' ? 24 : 1);
    const step = resolution === 'hourly' ? 3_600_000 : 86_400_000;
    for (let i = 0; i < steps; i++) {
      times.push(new Date(first + i * step).toISOString().slice(0, resolution === 'hourly' ? 13 : 10));
    }
  }

  let minutes = rows[0].time.slice(13, 16);
  return times.flatMap((time, i) => {
    const existing = byTime.get(time);
    if (existing) {
      minutes = existing.at(-1)!.time.slice(13, 16);
      return existing;
    }
    const [before, after] = [offsets.get(times[i - 1]), offsets.get(times[i + 1])];
    if (resolution === 'hourly' && before && after && before !== after) return [];
    return [{ time: resolution === 'hourly' ? time + minutes : time, ...empty } as Row];
  });
}

export const columnValues = (rows: Row[], parameter: Parameter): Array<number | null> =>
  rows.map((row) => row[parameter] ?? null);
export const hasValues = (rows: Row[], parameter: Parameter): boolean => rows.some((row) => row[parameter] != null);

export interface Extreme {
  value: number;
  time: string;
}
export interface Summary {
  count: number;
  mean: number;
  sum: number;
  min: Extreme;
  max: Extreme;
}
export function summarize(rows: Row[], parameter: Parameter): Summary | null {
  const values = rows.flatMap((row) => (row[parameter] == null ? [] : [{ value: row[parameter]!, time: row.time }]));
  if (!values.length) return null;
  return {
    count: values.length,
    mean: mean(values.map((v) => v.value)),
    sum: sum(values.map((v) => v.value)),
    min: values.reduce((a, b) => (b.value < a.value ? b : a)),
    max: values.reduce((a, b) => (b.value > a.value ? b : a))
  };
}

/** Longest gap in days or hours whose normals are interpolated: within a month they change evenly */
const MAX_NORMAL_GAP = 31;

/** What is normal for a value; null if it isn't compared */
function normalOf(row: Row, parameter: Parameter): number | null {
  const [value, anomaly] = [row[parameter], row.anomalies?.[parameter]];
  // Without the noise of binary fractions
  return value == null || anomaly == null ? null : Math.round((value - anomaly) * 1000) / 1000;
}

/**
 * What is normal for each row, also for those without a value: months have their own normals,
 * years the same as any other year, days are interpolated within short gaps
 */
export function rowNormals(
  rows: Row[],
  parameter: Parameter,
  resolution: Resolution,
  normals?: Normals | null
): Array<number | null> {
  if (resolution === 'monthly') {
    return rows.map((row) => normals?.[parameter]?.[Number(row.time.slice(5, 7)) - 1] ?? null);
  }
  const values = rows.map((row) => normalOf(row, parameter));
  if (resolution === 'annual') {
    const known = values.find((value) => value !== null) ?? null;
    return values.map(() => known);
  }
  const isMissing = (i: number) => rows[i][parameter] == null;
  for (let i = 1; i < rows.length; i++) {
    if (!isMissing(i) || values[i - 1] === null) continue;
    let end = i;
    while (end < rows.length && isMissing(end)) end++;
    const [before, after] = [values[i - 1]!, values[end] ?? null];
    if (after !== null && end - i <= MAX_NORMAL_GAP) {
      const length = end - i + 1;
      for (let k = i; k < end; k++) values[k] = before + ((after - before) * (k - i + 1)) / length;
    }
    i = end;
  }
  return values;
}

/** Mean or total of the rows with data and what is normal for just these rows */
export function comparison(rows: Row[], parameter: Parameter): { value: number; normal: number } | null {
  const pairs = rows.flatMap((row) => {
    const normal = normalOf(row, parameter);
    return normal === null ? [] : [[row[parameter]!, normal]];
  });
  if (!pairs.length) return null;
  const combine = isTotal(parameter) ? sum : mean;
  return { value: combine(pairs.map(([v]) => v)), normal: combine(pairs.map(([, n]) => n)) };
}

/** Running total; missing values count as zero, but aren't drawn before the first and after the last value */
export function accumulate(values: Array<number | null>): Array<number | null> {
  const last = values.length - 1 - [...values].reverse().findIndex((v) => v !== null);
  const first = values.findIndex((v) => v !== null);
  let total = 0;
  return values.map((value, i) => {
    total += value ?? 0;
    return first >= 0 && i >= first && i <= last ? total : null;
  });
}

/** Index of the compass direction (N, NE, …) */
export const compassIndex = (direction: number): number => Math.round((((direction % 360) + 360) % 360) / 45) % 8;

/** Most common compass direction in degrees, of two the one with more wind; null if it's calm */
export function commonDirection(directions: Array<number | null>, speeds: Array<number | null>): number | null {
  const sectors = Array.from({ length: 8 }, (_, i) => ({ degrees: i * 45, count: 0, wind: 0 }));
  directions.forEach((direction, i) => {
    if (direction === null || !speeds[i]) return;
    const sector = sectors[compassIndex(direction)];
    sector.count++;
    sector.wind += speeds[i]!;
  });
  const [first] = sectors.sort((a, b) => b.count - a.count || b.wind - a.wind);
  return first.count ? first.degrees : null;
}

/* Axis ------------------------------------------------------------------------- */

export interface Tick {
  index: number;
  kind: 'hour' | 'day' | 'month' | 'year';
}

/** At most `max` labels at round positions: midnight, the first of a month, January, … */
export function timeTicks(times: string[], resolution: Resolution, max: number): Tick[] {
  const candidates = (kind: Tick['kind'], matches: (time: string) => boolean): Tick[] =>
    times.flatMap((time, index) => (matches(time) ? [{ index, kind }] : []));
  /** The smallest step which leaves few enough labels */
  const pick = (options: Tick[][]) => options.find((ticks) => ticks.length <= max && ticks.length > 1);
  const hour = (time: string) => Number(time.slice(11, 13));
  const month = (time: string) => Number(time.slice(5, 7));
  const year = (time: string) => Number(time.slice(0, 4));
  const everyMonth = (step: number, day: (time: string) => boolean) =>
    candidates('month', (time) => day(time) && (month(time) - 1) % step === 0);
  const everyYear = (step: number, day: (time: string) => boolean) =>
    candidates('year', (time) => day(time) && month(time) === 1 && year(time) % step === 0);
  const calendar = (day: (time: string) => boolean) => [
    ...[1, 2, 3, 6].map((step) => everyMonth(step, day)),
    ...[1, 2, 5, 10, 20, 50].map((step) => everyYear(step, day))
  ];

  let options: Tick[][];
  if (resolution === 'annual') {
    options = [1, 2, 5, 10, 20, 50].map((step) => candidates('year', (time) => year(time) % step === 0));
  } else if (resolution === 'monthly') options = calendar(() => true);
  else {
    const isDay = (time: string) => resolution === 'daily' || hour(time) === 0;
    const days = candidates('day', isDay);
    options = [
      ...(resolution === 'hourly' && times.length <= 72
        ? [2, 3, 6, 12].map((step) => candidates('hour', (time) => hour(time) % step === 0))
        : []),
      ...[1, 2, 3, 5, 7].map((step) => days.filter((_, i) => i % step === 0)),
      ...(days.length > 60 ? calendar((time) => time.slice(8, 10) === '01' && isDay(time)) : [])
    ];
    // Long periods start with months, not with every seventh day
    if (days.length > 60) options = options.slice(-10);
  }
  const ticks = pick(options);
  if (ticks) return ticks;
  const step = Math.max(1, Math.ceil(times.length / max));
  const kind =
    resolution === 'hourly' ? 'hour' : resolution === 'daily' ? 'day' : resolution === 'monthly' ? 'month' : 'year';
  return times.flatMap((_, index) => (index % step === 0 ? [{ index, kind }] : []));
}
