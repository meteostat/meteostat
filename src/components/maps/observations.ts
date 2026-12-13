/**
 * Observation time series per weather station and parameter, built from observations.parquet
 * (one row per station, time and source; covers the last few days) and stations.parquet
 * (coordinates and names).
 *
 * The series are compact typed arrays (transferable from the Web Worker without copying), so
 * the map can show the observations at any time of the file's window: `valueAt()` finds a
 * station's latest observation at or before that time with a binary search.
 *
 * Pure functions, so they run in the Web Worker (observations.worker.ts) and in unit tests.
 */
import type { MapColumn } from './parameters';

/** An observation is shown for up to this long after it was made */
export const MAX_AGE = 2 * 60 * 60 * 1000;

/** The timeline covers at most this period before the newest observation */
export const TIMELINE_PERIOD = 72 * 60 * 60 * 1000;

const MINUTE = 60 * 1000;
const HOUR = 60 * MINUTE;

/** [value, observation time in ms since epoch] */
export type ObservedValue = [number, number];

export interface MapStation {
  /** Index into the series */
  index: number;
  id: string;
  name: string;
  country: string;
  lat: number;
  lon: number;
  elevation: number | null;
}

/**
 * Observations of one parameter: the entries of station i are offsets[i] … offsets[i + 1] - 1,
 * sorted by time. Only non-null values are stored.
 */
export interface ObservationSeries {
  offsets: Int32Array;
  /** Time since ObservationData.base, in ObservationData.unit (minutes unless set) */
  minutes: Uint16Array;
  values: Float32Array;
  /**
   * Source of each value: 0 if unknown, otherwise ObservationData.sources[id - 1]
   * (observations.parquet only: the map doesn't load the source columns of the bulk files)
   */
  sources?: Uint8Array;
}

export interface ObservationData {
  stations: MapStation[];
  /** Per column of the data set (e.g. the daily data have no wind direction) */
  series: Partial<Record<MapColumn, ObservationSeries>>;
  /** Time of minute 0 of the series (ms since epoch) */
  base: number;
  /**
   * Time unit of the series' `minutes` (ms), default one minute. Uint16 spans 45 days of
   * minutes: a year of monthly data uses hours instead.
   */
  unit?: number;
  /** Oldest and newest observation time (ms since epoch); null if there are no observations */
  oldest: number | null;
  updated: number | null;
  /** Source names (e.g. "metar") the series' `sources` refer to */
  sources: string[];
}

/** Columns in the order they're requested from observations.parquet */
export type ObservationRow = [string, Date | number | bigint, string | null, ...Array<number | null>];

export interface StationRow {
  id: string;
  name: string;
  names?: Record<string, string> | null;
  country: string;
  latitude: number | null;
  longitude: number | null;
  elevation?: number | null;
}

const toMs = (time: Date | number | bigint): number =>
  time instanceof Date ? time.getTime() : typeof time === 'bigint' ? Number(time) : time;

const isValue = (value: unknown): value is number => typeof value === 'number' && !Number.isNaN(value);

/**
 * @param allRows     [station, time, source, ...values] in the order of `columns`
 * @param columns     Parameter columns contained in each row after station, time and source
 * @param stationRows Weather station metadata
 * @param locale      Language of the station names
 * @param latest      Ignore observations after this time (ms since epoch), e.g. when the file was generated
 * @param unit        Time unit of the series (ms): all times must be multiples of it; the series
 *                    cover 0xfffe units before the newest time
 */
export function buildObservations(
  allRows: ObservationRow[],
  columns: readonly MapColumn[],
  stationRows: StationRow[],
  locale = 'en',
  latest = Infinity,
  unit = MINUTE
): ObservationData {
  // A single row with a wrong (future) time would move "now" and hide all other observations
  const rows = Number.isFinite(latest) ? allRows.filter((row) => toMs(row[1]) <= latest) : allRows;
  let updated = -Infinity;
  for (const row of rows) updated = Math.max(updated, toMs(row[1]));
  // Times are stored as Uint16: keep the window within 0xfffe units, e.g. 45 days of minutes
  // (observations.parquet covers a few days)
  const base = Number.isFinite(updated) ? Math.floor((updated - 0xfffe * unit) / unit) * unit : 0;

  // Stations that have coordinates and at least one observation
  const reporting = new Set(rows.map((row) => row[0]));
  const stations: MapStation[] = [];
  const indexOf = new Map<string, number>();
  for (const meta of stationRows) {
    if (!reporting.has(meta.id) || meta.latitude === null || meta.longitude === null) continue;
    indexOf.set(meta.id, stations.length);
    stations.push({
      index: stations.length,
      id: meta.id,
      name: meta.names?.[locale] || meta.name,
      country: meta.country,
      lat: meta.latitude,
      lon: meta.longitude,
      elevation: meta.elevation ?? null
    });
  }

  // Rows that belong to a known station, in time order per station
  // (the file is sorted by station and time; sort anyway, it's cheap if it is)
  const entries: Array<{ station: number; time: number; row: ObservationRow }> = [];
  let oldest = Infinity;
  for (const row of rows) {
    const station = indexOf.get(row[0]);
    const time = toMs(row[1]);
    if (station === undefined || time < base) continue;
    oldest = Math.min(oldest, time);
    entries.push({ station, time, row });
  }
  entries.sort((a, b) => a.station - b.station || a.time - b.time);

  // Sources as 1-based ids (0: unknown), if the rows have any
  const sources: string[] = [];
  const sourceIds = new Map<string, number>();
  for (const { row } of entries) {
    const source = row[2];
    if (source && !sourceIds.has(source) && sources.length < 255) {
      sources.push(source);
      sourceIds.set(source, sources.length);
    }
  }

  const series: Partial<Record<MapColumn, ObservationSeries>> = {};
  columns.forEach((column, c) => {
    // Count the values per station, then fill
    const offsets = new Int32Array(stations.length + 1);
    for (const { station, row } of entries) {
      if (isValue(row[c + 3])) offsets[station + 1]++;
    }
    for (let i = 0; i < stations.length; i++) offsets[i + 1] += offsets[i];
    const minutes = new Uint16Array(offsets[stations.length]);
    const values = new Float32Array(offsets[stations.length]);
    const ids = sources.length ? new Uint8Array(offsets[stations.length]) : undefined;
    const next = offsets.slice(0, stations.length);
    for (const { station, time, row } of entries) {
      const value = row[c + 3];
      if (!isValue(value)) continue;
      const position = next[station]++;
      minutes[position] = Math.round((time - base) / unit);
      values[position] = value;
      if (ids && row[2]) ids[position] = sourceIds.get(row[2]) ?? 0;
    }
    series[column] = ids ? { offsets, minutes, values, sources: ids } : { offsets, minutes, values };
  });

  return {
    stations,
    series,
    base,
    ...(unit === MINUTE ? {} : { unit }),
    oldest: Number.isFinite(oldest) ? oldest : null,
    updated: Number.isFinite(updated) ? updated : null,
    sources
  };
}

/** Position of the latest entry of a station at or before `time`, if it's at most `maxAge` old */
function entryAt(
  data: Pick<ObservationData, 'base' | 'unit'>,
  series: ObservationSeries,
  station: number,
  time: number,
  maxAge: number
): number | undefined {
  const unit = data.unit ?? MINUTE;
  const target = (time - data.base) / unit;
  let low = series.offsets[station];
  let high = series.offsets[station + 1] - 1;
  if (high < low || series.minutes[low] > target) return undefined;
  // Last entry with minutes <= target
  while (low < high) {
    const middle = (low + high + 1) >> 1;
    if (series.minutes[middle] <= target) low = middle;
    else high = middle - 1;
  }
  return time - (data.base + series.minutes[low] * unit) > maxAge ? undefined : low;
}

/**
 * Latest observation of a station at or before `time`, if it's at most `maxAge` old
 * (hourly data: 0, only values of exactly that hour)
 */
export function valueAt(
  data: Pick<ObservationData, 'base' | 'unit'>,
  series: ObservationSeries | undefined,
  station: number,
  time: number,
  maxAge = MAX_AGE
): ObservedValue | undefined {
  const entry = series && entryAt(data, series, station, time, maxAge);
  if (entry === undefined) return undefined;
  // Float32 → the value as reported (e.g. 1013.2, not 1013.2000122)
  return [Number(series!.values[entry].toPrecision(6)), data.base + series!.minutes[entry] * (data.unit ?? MINUTE)];
}

/** Source of the value `valueAt()` returns, if known */
export function sourceAt(
  data: Pick<ObservationData, 'base' | 'unit' | 'sources'>,
  series: ObservationSeries | undefined,
  station: number,
  time: number,
  maxAge = MAX_AGE
): string | undefined {
  if (!series?.sources) return undefined;
  const entry = entryAt(data, series, station, time, maxAge);
  const id = entry === undefined ? 0 : series.sources[entry];
  return id ? data.sources[id - 1] : undefined;
}

/**
 * Times the timeline offers: full hours of the last TIMELINE_PERIOD, then the newest
 * observation time ("now")
 */
export function timelineSteps(data: Pick<ObservationData, 'oldest' | 'updated'>): number[] {
  if (data.updated === null || data.oldest === null) return [];
  const steps: number[] = [];
  // Hours close to the start of the file would only show part of the stations
  const first = Math.max(data.oldest + MAX_AGE, data.updated - TIMELINE_PERIOD);
  for (let hour = Math.floor(data.updated / HOUR) * HOUR; hour >= first; hour -= HOUR) {
    steps.unshift(hour);
  }
  if (steps[steps.length - 1] !== data.updated) steps.push(data.updated);
  return steps;
}

/** A station and its value at the selected time, as drawn on the map */
export interface MapPoint {
  station: MapStation;
  value: number;
  time: number;
  /** Wind direction at the same time (for wind parameters) */
  wdir?: number;
}

/** Typed arrays of the data, to transfer them from the worker */
export const transferables = (data: ObservationData): ArrayBuffer[] =>
  Object.values(data.series).flatMap(
    (s) =>
      [s!.offsets.buffer, s.minutes.buffer, s.values.buffer, ...(s.sources ? [s.sources.buffer] : [])] as ArrayBuffer[]
  );
