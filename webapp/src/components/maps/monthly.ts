/**
 * Monthly map mode: one year of the monthly bulk file (https://data.meteostat.net/monthly.parquet).
 *
 * The file has one row group per year, so a year across all weather stations is a few range
 * requests instead of the whole file. The timeline shows the months of the selected month's year.
 *
 * Months are calendar months, not moments: they are handled as UTC midnight of their first day
 * (as stored in the file) and shown in UTC, so a month is the same in every time zone. In the
 * app, a month is the date of its first day (YYYY-MM-01, comparable like dates); the URL names
 * it as YYYY-MM.
 *
 * Pure functions, so they run in the Web Worker (bulk.worker.ts) and in unit tests.
 */

export const MONTHLY_FIRST_YEAR = 1900;

export const monthlyUrl = (): string => 'https://data.meteostat.net/monthly.parquet';

const pad = (value: number) => String(value).padStart(2, '0');

const MONTH_PATTERN = /^(\d{4})-(\d{2})(?:-(\d{2}))?$/;

/** First day of a month as YYYY-MM-DD (month 0-based, may be outside 0–11) */
const firstOf = (year: number, month: number): string => {
  const date = new Date(Date.UTC(year, month, 1));
  return `${date.getUTCFullYear()}-${pad(date.getUTCMonth() + 1)}-01`;
};

/** A month (YYYY-MM) or a date of it (YYYY-MM-DD) → its first day (YYYY-MM-01); null if invalid */
export function parseMonth(value: unknown): string | null {
  const match = typeof value === 'string' ? MONTH_PATTERN.exec(value) : null;
  if (!match) return null;
  const [year, month] = [Number(match[1]), Number(match[2])];
  if (month < 1 || month > 12) return null;
  if (match[3] !== undefined) {
    const day = Number(match[3]);
    if (day < 1 || day > new Date(Date.UTC(year, month, 0)).getUTCDate()) return null;
  }
  return firstOf(year, month - 1);
}

/** First and last month the map offers (YYYY-MM-01): up to the previous month, the latest full one */
export const firstMonthlyDate = (): string => `${MONTHLY_FIRST_YEAR}-01-01`;
export function lastMonthlyDate(now = Date.now()): string {
  const today = new Date(now);
  const last = firstOf(today.getFullYear(), today.getMonth() - 1);
  return last < firstMonthlyDate() ? firstMonthlyDate() : last;
}

/** Month from the URL (?date=YYYY-MM or a date of it) if it's offered, otherwise the previous month */
export function monthlyDate(value: unknown, now = Date.now()): string {
  const month = parseMonth(value);
  return month !== null && month >= firstMonthlyDate() && month <= lastMonthlyDate(now) ? month : lastMonthlyDate(now);
}

/** The month `months` months before or after a month (YYYY-MM-01) */
export const shiftMonth = (value: string, months: number): string =>
  firstOf(Number(value.slice(0, 4)), Number(value.slice(5, 7)) - 1 + months);

/** UTC midnight of a month's first day → YYYY-MM (URL) */
export const formatMonth = (time: number): string => new Date(time).toISOString().slice(0, 7);

/** UTC midnight of a month's first day → the first day of the next month */
export function nextMonth(time: number): number {
  const date = new Date(time);
  return Date.UTC(date.getUTCFullYear(), date.getUTCMonth() + 1, 1);
}

/** Year of a month (YYYY-MM-01): [January 1st, January 1st of the next year) as UTC midnights */
export function yearRange(value: string): [number, number] {
  const year = Number(value.slice(0, 4));
  return [Date.UTC(year, 0, 1), Date.UTC(year + 1, 0, 1)];
}

/**
 * Months the timeline offers: the months of the year up to the newest month with data (UTC
 * midnights of their first day)
 * @param updated Newest month with data, null if there is none
 */
export function monthlySteps(from: number, to: number, updated: number | null): number[] {
  if (updated === null) return [];
  const steps: number[] = [];
  for (let month = from; month < to && month <= updated; month = nextMonth(month)) steps.push(month);
  return steps;
}
