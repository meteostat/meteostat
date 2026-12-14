/**
 * Daily map mode: one month of the yearly daily bulk files (https://data.meteostat.net/daily/{year}.parquet).
 *
 * The files have one row group per date, so a month across all weather stations is a few MB of
 * range requests instead of the whole file. Only files from DAILY_FIRST_YEAR on have this layout
 * (older files are converted gradually), so the map offers these years only.
 *
 * Dates are calendar dates, not moments: they are handled as UTC midnight (as stored in the
 * files) and shown in UTC, so a date is the same in every time zone.
 *
 * Pure functions, so they run in the Web Worker (bulk.worker.ts) and in unit tests.
 */
import { formatDate, parseDate } from './hourly';

export const DAILY_FIRST_YEAR = 2026;

export const dailyUrl = (year: number): string => `https://data.meteostat.net/daily/${year}.parquet`;

export const DAY = 24 * 60 * 60 * 1000;

/** First and last date the map offers (YYYY-MM-DD): up to yesterday, the latest full day */
export const firstDailyDate = (): string => `${DAILY_FIRST_YEAR}-01-01`;
export function lastDailyDate(now = Date.now()): string {
  const yesterday = new Date(now);
  yesterday.setDate(yesterday.getDate() - 1);
  const last = formatDate(yesterday.getTime());
  return last < firstDailyDate() ? firstDailyDate() : last;
}

/** Date from the URL (?date=YYYY-MM-DD) if it's within the offered dates, otherwise yesterday */
export function dailyDate(value: unknown, now = Date.now()): string {
  const valid = parseDate(value) !== null && typeof value === 'string';
  return valid && value >= firstDailyDate() && value <= lastDailyDate(now) ? value : lastDailyDate(now);
}

/** A YYYY-MM-DD date → its UTC midnight (ms since epoch), as in the files */
export const utcDate = (value: string): number =>
  Date.UTC(Number(value.slice(0, 4)), Number(value.slice(5, 7)) - 1, Number(value.slice(8, 10)));

/** UTC midnight → YYYY-MM-DD */
export const formatUtcDate = (time: number): string => new Date(time).toISOString().slice(0, 10);

/** Month of a YYYY-MM-DD date: [first day, first day of the next month) as UTC midnights */
export function monthRange(value: string): [number, number] {
  const year = Number(value.slice(0, 4));
  const month = Number(value.slice(5, 7)) - 1;
  return [Date.UTC(year, month, 1), Date.UTC(year, month + 1, 1)];
}

/**
 * Dates the timeline offers: the days of the month up to the newest date with data (UTC midnights)
 * @param updated Newest date with data, null if there is none
 */
export function dailySteps(from: number, to: number, updated: number | null): number[] {
  if (updated === null) return [];
  const steps: number[] = [];
  for (let day = from; day < to && day <= updated; day += DAY) steps.push(day);
  return steps;
}
