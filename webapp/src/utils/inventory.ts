/**
 * Periods of a weather station's data, from the inventory of the Meteostat API. Shared by the app and
 * the edge worker (keep this module framework-free).
 */
export interface InventoryRow {
  provider: string;
  parameter: string;
  start: string;
  end: string;
  completeness: number;
}

/** First and last day with data */
export interface DataRange {
  start: string;
  end: string;
}

export type Granularity = 'hourly' | 'daily' | 'monthly';

/** Forecasts and reanalyses: available for places where nothing is measured (anymore) */
const MODELS = new Set(['dwd_mosmix', 'metno_forecast', 'era5', 'reanalysis']);
/** Meteostat's merged data sets, which also contain model data */
const MERGED = new Set(['hourly', 'daily', 'monthly', 'daily_derived', 'monthly_derived']);
const DAILY_PROVIDERS = new Set(['ghcnd']);
const MONTHLY_PROVIDERS = new Set(['climat']);

/** Forecasts and reanalyses instead of measurements */
export const isModel = (provider: string): boolean => MODELS.has(provider);
/** Providers of some values, which are separated by spaces each: measurements first, then models */
export function providersOf(sources: Array<string | null | undefined>): string[] {
  const providers = [...new Set(sources.flatMap((source) => source?.split(' ').filter(Boolean) ?? []))];
  return providers.sort((a, b) => Number(isModel(a)) - Number(isModel(b)));
}

/** Meteostat's own data sets, combined from the sources */
export const isMerged = (provider: string): boolean => MERGED.has(provider);

export function granularityOf(provider: string): Granularity {
  if (provider.endsWith('_daily') || DAILY_PROVIDERS.has(provider)) return 'daily';
  if (provider.endsWith('_monthly') || MONTHLY_PROVIDERS.has(provider)) return 'monthly';
  return 'hourly';
}

function unionOf(rows: InventoryRow[]): DataRange | null {
  if (!rows.length) return null;
  return {
    start: rows.reduce((min, row) => (row.start < min ? row.start : min), rows[0].start),
    end: rows.reduce((max, row) => (row.end > max ? row.end : max), rows[0].end)
  };
}

/** Period with measurements of any provider, null if there are only model data */
export const observedRange = (rows: InventoryRow[]): DataRange | null =>
  unionOf(rows.filter(({ provider }) => !MODELS.has(provider) && !MERGED.has(provider)));

/**
 * Period with hourly, daily or monthly measurements. Meteostat computes daily from hourly values
 * and monthly values from both.
 */
export function inventoryRange(rows: InventoryRow[], granularity: Granularity): DataRange | null {
  if (granularity === 'monthly') {
    const merged = unionOf(rows.filter(({ provider }) => provider === 'monthly'));
    const observed = observedRange(rows);
    if (!merged || !observed) return null;
    const range = {
      start: merged.start > observed.start ? merged.start : observed.start,
      end: merged.end < observed.end ? merged.end : observed.end
    };
    return range.start <= range.end ? range : null;
  }
  const levels: Granularity[] = granularity === 'hourly' ? ['hourly'] : ['hourly', 'daily'];
  return observedRange(rows.filter(({ provider }) => levels.includes(granularityOf(provider))));
}

/** Part of a period in which the best source is equally complete */
export interface Coverage {
  /** Days since 1970; `to` is exclusive */
  from: number;
  to: number;
  /** Percent */
  completeness: number;
}

export const dayNumber = (date: string): number => Math.floor(Date.parse(date) / 86_400_000);

/** When there are data, with the completeness of the best source at each time; gaps are left out */
export function coverage(rows: InventoryRow[]): Coverage[] {
  const spans = rows.map((row) => ({
    from: dayNumber(row.start),
    to: dayNumber(row.end) + 1,
    completeness: row.completeness
  }));
  const bounds = [...new Set(spans.flatMap(({ from, to }) => [from, to]))].sort((a, b) => a - b);
  const result: Coverage[] = [];
  bounds.slice(1).forEach((to, i) => {
    const from = bounds[i];
    const sources = spans.filter((span) => span.from <= from && span.to >= to);
    if (!sources.length) return;
    const completeness = Math.max(...sources.map((span) => span.completeness));
    const last = result.at(-1);
    if (last?.to === from && last.completeness === completeness) last.to = to;
    else result.push({ from, to, completeness });
  });
  return result;
}
