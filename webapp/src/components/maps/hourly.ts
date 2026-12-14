/**
 * Hourly map mode: one day of the yearly hourly bulk files (https://data.meteostat.net/hourly/{year}.parquet).
 *
 * The files have one row group per UTC day, so a day across all weather stations is a few MB
 * of range requests instead of the whole file. Only files from HOURLY_FIRST_YEAR on have this
 * layout (older files are converted gradually), so the map offers these years only.
 *
 * A day is the visitor's local calendar day (the timeline shows local time): it usually spans
 * two UTC row groups.
 *
 * Pure functions, so they run in the Web Worker (bulk.worker.ts) and in unit tests.
 */

export const HOURLY_FIRST_YEAR = 2026;

/** Start of the first available hour (the earliest local day may start before it) */
export const HOURLY_START = Date.UTC(HOURLY_FIRST_YEAR, 0, 1);

export const hourlyUrl = (year: number): string => `https://data.meteostat.net/hourly/${year}.parquet`;

const HOUR = 60 * 60 * 1000;

const pad = (value: number) => String(value).padStart(2, '0');

/** Local date of a time as YYYY-MM-DD */
export const formatDate = (time: number): string => {
  const date = new Date(time);
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
};

const DATE_PATTERN = /^(\d{4})-(\d{2})-(\d{2})$/;

/** Local midnight at the start of a YYYY-MM-DD date; null if it isn't a valid date */
export function parseDate(value: unknown): number | null {
  const match = typeof value === 'string' ? DATE_PATTERN.exec(value) : null;
  if (!match) return null;
  const [year, month, day] = match.slice(1).map(Number);
  const date = new Date(year, month - 1, day);
  return date.getFullYear() === year && date.getMonth() === month - 1 && date.getDate() === day ? date.getTime() : null;
}

/** First and last date the map offers (YYYY-MM-DD) */
export const firstDate = (): string => `${HOURLY_FIRST_YEAR}-01-01`;
export const lastDate = (now = Date.now()): string => formatDate(now);

/** Date from the URL if it's within the offered dates, otherwise yesterday (the latest full day) */
export function hourlyDate(value: unknown, now = Date.now()): string {
  const parsed = parseDate(value);
  if (parsed !== null && typeof value === 'string' && value >= firstDate() && value <= lastDate(now)) return value;
  const yesterday = new Date(now);
  yesterday.setDate(yesterday.getDate() - 1);
  const fallback = formatDate(yesterday.getTime());
  return fallback < firstDate() ? firstDate() : fallback;
}

/** The date `days` days before or after a YYYY-MM-DD date */
export function shiftDate(value: string, days: number): string {
  const date = new Date(parseDate(value) ?? Date.now());
  date.setDate(date.getDate() + days);
  return formatDate(date.getTime());
}

/** Local day of a YYYY-MM-DD date: [start, end) in ms since epoch (23 or 25 hours on DST changes) */
export function dayRange(value: string): [number, number] {
  const start = parseDate(value);
  if (start === null) throw new Error(`Invalid date: ${value}`);
  const end = new Date(start);
  end.setDate(end.getDate() + 1);
  return [start, end.getTime()];
}

/** UTC years a time range [from, to) touches, from the first available year on */
export function yearsOf(from: number, to: number, firstYear = HOURLY_FIRST_YEAR): number[] {
  const years: number[] = [];
  const first = Math.max(new Date(from).getUTCFullYear(), firstYear);
  for (let year = first; year <= new Date(to - 1).getUTCFullYear(); year++) years.push(year);
  return years;
}

/** Row count and time range of a row group (from the Parquet metadata statistics) */
export interface RowGroupInfo {
  rows: number;
  /** ms since epoch; null without statistics */
  min: number | null;
  max: number | null;
}

/**
 * Rows to read for a time range [from, to): [rowStart, rowEnd) spanning the row groups that
 * overlap the range, or null if none does. Row groups without statistics are included.
 */
export function rowRange(groups: RowGroupInfo[], from: number, to: number): [number, number] | null {
  let start = 0;
  let range: [number, number] | null = null;
  for (const group of groups) {
    const end = start + group.rows;
    const overlaps = (group.min === null || group.min < to) && (group.max === null || group.max >= from);
    if (overlaps) range = range ? [range[0], end] : [start, end];
    start = end;
  }
  return range;
}

/**
 * Times the timeline offers: the full hours of the day that have data (ms since epoch)
 * @param updated Newest hour with data, null if there is none
 */
export function hourlySteps(from: number, to: number, updated: number | null): number[] {
  if (updated === null) return [];
  const steps: number[] = [];
  const last = Math.min(to - 1, updated);
  for (let hour = Math.ceil(Math.max(from, HOURLY_START) / HOUR) * HOUR; hour <= last; hour += HOUR) {
    steps.push(hour);
  }
  return steps;
}

/** Hour in the URL as UTC, so a link shows the same moment in every time zone, e.g. 2026-12-02T14Z */
export const formatHour = (time: number): string => `${new Date(time).toISOString().slice(0, 13)}Z`;

const HOUR_PATTERN = /^(\d{4})-(\d{2})-(\d{2})T(\d{2})Z$/;

/** A full UTC hour (YYYY-MM-DDTHHZ) → ms since epoch; null if it isn't a valid hour */
export function parseHour(value: unknown): number | null {
  const match = typeof value === 'string' ? HOUR_PATTERN.exec(value) : null;
  if (!match) return null;
  const time = Date.parse(`${match[1]}-${match[2]}-${match[3]}T${match[4]}:00:00Z`);
  return Number.isNaN(time) || formatHour(time) !== value ? null : time;
}

/**
 * Day and hour of the hourly map from the URL: ?time=YYYY-MM-DDTHHZ (the local day of that hour),
 * else ?date=YYYY-MM-DD, else yesterday
 * @returns time: the hour to select, null if the URL doesn't name an available one
 */
export function hourlySelection(
  query: Record<string, unknown>,
  now = Date.now()
): { date: string; time: number | null } {
  const time = parseHour(query.time);
  if (time !== null && time >= HOURLY_START && time <= now) return { date: formatDate(time), time };
  return { date: hourlyDate(query.date, now), time: null };
}
