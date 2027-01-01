/**
 * Client of the Meteostat API (api/ in this repository): weather stations, time series and climate
 * normals, for weather stations and for any location.
 */
import { ApiError, fetchJson } from './api';
import type { InventoryRow } from './inventory';

/** Base URL; VITE_API points a local webapp to a local Meteostat API */
export const API: string = import.meta.env?.VITE_API || 'https://api.meteostat.net';

export type SeriesEndpoint = 'hourly' | 'daily' | 'monthly' | 'annual' | 'normals';
export type Parameter =
  | 'temp'
  | 'dwpt'
  | 'tmin'
  | 'tmax'
  | 'txmn'
  | 'txmx'
  | 'rhum'
  | 'prcp'
  | 'snwd'
  | 'wdir'
  | 'wspd'
  | 'wpgt'
  | 'pres'
  | 'tsun'
  | 'cldc'
  | 'coco';

/** One row of a time series: every requested parameter, null if missing */
export type Row = { time: string } & Partial<Record<Parameter, number | null>> & {
    /** Providers of each value, separated by spaces (option `sources`) */
    sources?: Partial<Record<Parameter, string>> | null;
    /** Differences from what is normal at this time (option `anomalies`) */
    anomalies?: Partial<Record<Parameter, number | null>> | null;
  };

/** Linear trend of a station's annual values, from the first to the last year with data */
export interface Trend {
  start: number;
  end: number;
  /** Change per decade */
  slope: number;
  /** Values of the trend line in the first and last year */
  start_value: number;
  end_value: number;
  /** Whether it is distinguishable from random variations */
  significant: boolean;
}

/** Climate normals of each month, January to December */
export type Normals = Partial<Record<Parameter, Array<number | null>>>;

export interface License {
  name: string;
  url: string | null;
}

export interface SeriesMeta {
  units: Record<string, string>;
  attribution: string;
  licenses: License[];
  /** Points: the weather stations the data was interpolated from, nearest first */
  stations?: Array<{ id: string; name: string; distance: number }>;
  /** What the anomalies refer to, and the reference period; null without normals (option `anomalies`) */
  normals?: Normals | null;
  normals_period?: { start: number; end: number } | null;
  /** Of parameters with enough data (option `trends`) */
  trends?: Partial<Record<Parameter, Trend>>;
  /** Normals */
  period?: { start: number; end: number };
  completeness?: number;
  /** Normals: Köppen–Geiger climate class, e.g. "Cfb" */
  climate?: string | null;
}

export interface Series {
  meta: SeriesMeta;
  data: Row[];
}

/** Where data comes from: a weather station, or a location (interpolated from nearby stations) */
export interface Source {
  /** Weather station ID; null: interpolated data for the coordinates */
  station: string | null;
  lat: number;
  lon: number;
  /** Elevation in meters; adjusts interpolated temperatures */
  elevation?: number | null;
}

export interface SeriesOptions {
  start?: string | number;
  end?: string | number;
  parameters?: Parameter[];
  imperial?: boolean;
  /** Include model data (API default: true) */
  model?: boolean;
  /** Include the providers of each value */
  sources?: boolean;
  /** Compare the values with the climate normals */
  anomalies?: boolean;
  /** Annual data of stations only */
  trends?: boolean;
  /** Hourly data only */
  timezone?: string | null;
}

export interface Station {
  id: string;
  name: string;
  /** Names in other languages by locale */
  names: Record<string, string>;
  country: string;
  region: string | null;
  latitude: number;
  longitude: number;
  elevation: number | null;
  timezone: string | null;
  identifiers: Record<string, string>;
  /** Distance from the requested location in meters */
  distance?: number;
}

/** Name of a station in the visitor's language */
export const stationLabel = (station: Pick<Station, 'name' | 'names'>, locale: string): string =>
  station.names?.[locale] || station.name;

/** Coordinates of a place; stations are part of the path */
function locationQuery(source: Source): URLSearchParams {
  const query = new URLSearchParams();
  if (source.station) return query;
  query.set('lat', String(source.lat));
  query.set('lon', String(source.lon));
  if (typeof source.elevation === 'number' && Number.isFinite(source.elevation)) {
    query.set('elevation', String(Math.round(source.elevation)));
  }
  return query;
}

export function seriesUrl(endpoint: SeriesEndpoint, source: Source, options: SeriesOptions = {}): string {
  const query = locationQuery(source);
  if (options.start !== undefined) query.set('start', String(options.start));
  if (options.end !== undefined) query.set('end', String(options.end));
  if (options.parameters) query.set('parameters', options.parameters.join(','));
  if (options.timezone) query.set('timezone', options.timezone);
  if (options.imperial) query.set('units', 'imperial');
  if (options.model === false) query.set('model', 'false');
  if (options.sources) query.set('sources', 'true');
  if (options.anomalies) query.set('anomalies', 'true');
  if (options.trends) query.set('trends', 'true');
  const path = source.station ? `/stations/${encodeURIComponent(source.station)}/${endpoint}` : `/point/${endpoint}`;
  const search = query.toString();
  return `${API}${path}${search ? `?${search}` : ''}`;
}

/** Interpolating the full history of ten stations takes a few seconds */
const TIMEOUT = 45_000;

/** Data of many stations: the API works on four requests per visitor at a time and rejects others (429) */
const HEAVY = [`${API}/point/`, `${API}/app/reference`];
const MAX_POINT_REQUESTS = 3;
/** Waiting times before a request the API was too busy for is repeated */
const RETRY_DELAYS = [1000, 2000, 4000];
let running = 0;
const waiting: Array<() => void> = [];

async function queued<T>(load: () => Promise<T>, signal: AbortSignal): Promise<T> {
  // A finished request hands its place over to the next one
  if (running >= MAX_POINT_REQUESTS) {
    await new Promise<void>((resolve, reject) => {
      waiting.push(resolve);
      signal.addEventListener('abort', () => {
        const index = waiting.indexOf(resolve);
        if (index < 0) return;
        waiting.splice(index, 1);
        reject(signal.reason);
      });
    });
  } else running++;
  try {
    return await load();
  } finally {
    const next = waiting.shift();
    if (next) next();
    else running--;
  }
}

const wait = (time: number, signal: AbortSignal) =>
  new Promise<void>((resolve, reject) => {
    if (signal.aborted) return reject(signal.reason);
    const abort = () => {
      clearTimeout(timer);
      reject(signal.reason);
    };
    const timer = setTimeout(() => {
      signal.removeEventListener('abort', abort);
      resolve();
    }, time);
    signal.addEventListener('abort', abort, { once: true });
  });

/**
 * Repeat requests which were rejected because of too many at a time, e.g. from another tab. Not if
 * the hourly or daily limit is reached: then the API says how long to wait.
 */
async function patient<T>(load: () => Promise<T>, signal: AbortSignal): Promise<T> {
  for (const delay of RETRY_DELAYS) {
    try {
      return await load();
    } catch (error) {
      if (!(error instanceof ApiError && (error.status === 429 || error.status === 503))) throw error;
      if (error.retryAt !== undefined && error.retryAt > Date.now() + delay) throw error;
      await wait(delay, signal);
    }
  }
  return load();
}

/** Responses are reused for some minutes, so that switching between tabs doesn't load them again */
const CACHE_TIME = 10 * 60 * 1000;
const CACHE_SIZE = 60;
interface CacheEntry {
  time: number;
  promise: Promise<any>;
  controller: AbortController;
  /** How many callers wait for the response; those without a signal always do */
  users: number;
  settled: boolean;
}
const cache = new Map<string, CacheEntry>();

/** The request is aborted once nobody needs it anymore: all callers gave a signal, which was aborted */
function use(entry: CacheEntry, signal?: AbortSignal) {
  entry.users++;
  signal?.addEventListener('abort', () => {
    if (--entry.users === 0 && !entry.settled) entry.controller.abort(signal.reason);
  });
  return entry.promise;
}

export function cachedJson<T>(url: string, signal?: AbortSignal): Promise<T> {
  if (signal?.aborted) return Promise.reject(signal.reason);
  const entry = cache.get(url);
  if (entry && !entry.controller.signal.aborted && Date.now() - entry.time < CACHE_TIME) {
    return use(entry, signal);
  }
  const controller = new AbortController();
  const load = () =>
    patient(() => fetchJson<T>(url, { timeout: TIMEOUT, signal: controller.signal }), controller.signal);
  const promise = HEAVY.some((prefix) => url.startsWith(prefix)) ? queued(load, controller.signal) : load();
  const added: CacheEntry = { time: Date.now(), promise, controller, users: 0, settled: false };
  cache.delete(url);
  cache.set(url, added);
  // Failed requests can be repeated right away
  promise
    .catch(() => {
      if (cache.get(url)?.promise === promise) cache.delete(url);
    })
    .finally(() => (added.settled = true));
  while (cache.size > CACHE_SIZE) cache.delete(cache.keys().next().value as string);
  return use(added, signal);
}

export const fetchSeries = (
  endpoint: SeriesEndpoint,
  source: Source,
  options?: SeriesOptions,
  signal?: AbortSignal
): Promise<Series> => cachedJson<Series>(seriesUrl(endpoint, source, options), signal);

export async function fetchStation(id: string): Promise<Station> {
  return (await cachedJson<{ data: Station }>(`${API}/stations/${encodeURIComponent(id)}`)).data;
}

export async function fetchInventory(id: string): Promise<InventoryRow[]> {
  return (await cachedJson<{ data: InventoryRow[] }>(`${API}/stations/${encodeURIComponent(id)}/inventory`)).data;
}

/**
 * Annual data; for stations with the trends of all parameters with enough data. None for places:
 * the stations which their data is interpolated from change over time.
 */
export const fetchAnnual = (source: Source, options: SeriesOptions = {}, signal?: AbortSignal): Promise<Series> =>
  fetchSeries('annual', source, { ...options, trends: Boolean(source.station) }, signal);

/** The nearby station with a long record for comparisons over time, null if there is none */
export async function fetchReference(source: Source): Promise<Station | null> {
  const query = source.station ? new URLSearchParams({ station: source.station }) : locationQuery(source);
  return (await cachedJson<{ data: Station | null }>(`${API}/app/reference?${query}`)).data;
}

/** The nearest weather stations of a location, ordered by distance */
export async function fetchNearby(lat: number, lon: number, limit = 50): Promise<Station[]> {
  return (await cachedJson<{ data: Station[] }>(`${API}/stations?lat=${lat}&lon=${lon}&radius=100000&limit=${limit}`))
    .data;
}

/** Weather station IDs (Meteostat IDs have five characters) */
export const isStationId = (id: unknown): id is string => typeof id === 'string' && /^[A-Za-z0-9]{5}$/.test(id);
