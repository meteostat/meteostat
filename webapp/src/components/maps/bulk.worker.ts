/**
 * Web Worker: reads a time range of the hourly, daily or monthly bulk files (range requests for
 * the range's row groups: one per UTC day, date or year) and stations.parquet, and posts the
 * series per station and parameter.
 *
 * Unlike observations.worker.ts, it stays alive while the map is open: it keeps the file
 * metadata (~1 MB per year) and the stations, so switching days, months or years only fetches their data.
 *
 * The normals of the reference period are read once, when first needed (normals.ts): the
 * "normals" dataset shows them, and with `anomalies`, the monthly data include the temperature and
 * precipitation anomalies (tanm, panm) computed from them.
 *
 * Message in:  { id: number, dataset: BulkDataset, from: number, to: number, locale: string, anomalies?: boolean }
 * Message out: { id: number, ok: true, data: ObservationData } | { id: number, ok: false, error: string }
 */
import {
  asyncBufferFromUrl,
  parquetMetadataAsync,
  parquetRead,
  parquetReadObjects,
  type FileMetaData
} from 'hyparquet';
import { compressors } from 'hyparquet-compressors';
import {
  ANOMALY_COLUMNS,
  DAILY_COLUMNS,
  MONTHLY_COLUMNS,
  NORMALS_COLUMNS,
  OBSERVATION_COLUMNS,
  type MapColumn
} from './parameters';
import { buildObservations, transferables, type ObservationRow, type StationRow } from './observations';
import { HOURLY_FIRST_YEAR, hourlyUrl, rowRange, yearsOf, type RowGroupInfo } from './hourly';
import { DAILY_FIRST_YEAR, DAY, dailyUrl } from './daily';
import { MONTHLY_FIRST_YEAR, monthlyUrl, nextMonth } from './monthly';
import type { BulkDataset } from './loadBulk';
import {
  ANNUAL,
  annualNormal,
  NormalsAccumulator,
  normalOf,
  normalsSteps,
  precipitationAnomaly,
  referencePeriod,
  temperatureAnomaly,
  type StationNormals
} from './normals';

interface DatasetDefinition {
  url: (year: number) => string;
  firstYear: number;
  /** Time column (row groups are split by it) */
  time: string;
  columns: readonly MapColumn[];
  /** End of the period a row covers: it's complete (not a forecast) once that has passed */
  end: (time: number) => number;
  /** Time unit of the series (see buildObservations) */
  unit: number;
  /**
   * Longest time range a row group may cover: files not yet organized by time (e.g. one row
   * group per station) would have to be read whole, so they fail instead
   */
  maxSpan?: number;
}

const MINUTE = 60 * 1000;
const HOUR = 60 * MINUTE;

/** Data sets read from bulk files (the normals are computed from the monthly one) */
type FileDataset = Exclude<BulkDataset, 'normals'>;

const DATASETS: Record<FileDataset, DatasetDefinition> = {
  hourly: {
    url: hourlyUrl,
    firstYear: HOURLY_FIRST_YEAR,
    time: 'time',
    columns: OBSERVATION_COLUMNS,
    end: (time) => time,
    unit: MINUTE
  },
  daily: {
    url: dailyUrl,
    firstYear: DAILY_FIRST_YEAR,
    time: 'date',
    columns: DAILY_COLUMNS,
    end: (time) => time + DAY,
    unit: MINUTE
  },
  // A single file with one row group per year: a year of months exceeds 45 days of minutes
  monthly: {
    url: monthlyUrl,
    firstYear: MONTHLY_FIRST_YEAR,
    time: 'date',
    columns: MONTHLY_COLUMNS,
    end: nextMonth,
    unit: HOUR,
    maxSpan: 366 * DAY
  }
};

/**
 * Files organized by time have small metadata (~1 MB for a year of daily row groups). Larger
 * metadata means many more row groups, e.g. one per station: don't download it.
 */
const MAX_METADATA = 8 * 1024 * 1024;

const STATIONS_URL = 'https://data.meteostat.net/stations.parquet';

/**
 * fetch for the Parquet reader: only accepts partial responses to range requests. A server or
 * CDN that ignores the Range header answers with the whole file (~850 MB for a year of hourly
 * data, ~70 MB of daily data), which hyparquet would download: cancel it and fail instead (load() retries once).
 */
const rangeFetch: typeof fetch = async (input, init) => {
  const response = await fetch(input, {
    ...init,
    // Revalidate cached ranges (ETag): the current year's file is regenerated while the server
    // allows caching it for a day, and old and new ranges of a file must not be combined
    cache: 'no-cache',
    signal: init?.signal ?? AbortSignal.timeout(60_000)
  });
  if (!new Headers(init?.headers).has('range') || response.status === 206) return response;
  await response.body?.cancel();
  throw Object.assign(new Error(`${String(input)}: range request answered with HTTP ${response.status}`), {
    status: response.status
  });
};

/** The current year's file is regenerated regularly: read its metadata again after this time */
const METADATA_TTL = 15 * 60 * 1000;

interface BulkFile {
  url: string;
  byteLength: number;
  /** Last-Modified (ms since epoch), null if unknown */
  modified: number | null;
  metadata: FileMetaData;
  groups: RowGroupInfo[];
  loaded: number;
}

/** By URL */
const files = new Map<string, Promise<BulkFile>>();
let stations: Promise<StationRow[]> | null = null;
/** Years of the reference period read at the same time */
const NORMALS_CONCURRENCY = 5;
/** Monthly normals per station (read on the first request for anomalies) */
let normals: Promise<Map<string, StationNormals>> | null = null;

const toMs = (value: unknown): number | null =>
  value instanceof Date ? value.getTime() : typeof value === 'bigint' ? Number(value) : null;

async function openFile(url: string, timeColumn: string, maxSpan = Infinity): Promise<BulkFile> {
  // Size and date from the first byte (Content-Range is exposed via CORS): no separate HEAD request
  const probe = await rangeFetch(url, { headers: { Range: 'bytes=0-0' }, signal: AbortSignal.timeout(30_000) });
  await probe.body?.cancel();
  const byteLength = Number(probe.headers.get('content-range')?.split('/')[1]);
  if (!Number.isInteger(byteLength) || byteLength <= 0) throw new Error(`${url}: unknown file size`);
  const modified = Date.parse(probe.headers.get('last-modified') ?? '');
  const file = await asyncBufferFromUrl({ url, byteLength, fetch: rangeFetch });
  // Footer: metadata length (little-endian), then "PAR1"
  const footer = new DataView(await file.slice(byteLength - 8, byteLength));
  const metadataLength = footer.getUint32(0, true);
  if (metadataLength > MAX_METADATA)
    throw new Error(`${url}: not organized by time (${metadataLength} bytes of metadata)`);
  const metadata = await parquetMetadataAsync(file);
  // Time range per row group (one per day). Without it, every row group would have to be read
  // (the whole year): fail instead.
  const groups = metadata.row_groups.map((group, index) => {
    const column = group.columns.find((chunk) => chunk.meta_data?.path_in_schema.join('.') === timeColumn);
    const statistics = column?.meta_data?.statistics;
    const min = toMs(statistics?.min_value);
    const max = toMs(statistics?.max_value);
    if (!column) throw new Error(`${url}: no ${timeColumn} column`);
    if (min === null || max === null) throw new Error(`${url}: no time range in row group ${index}`);
    if (max - min > maxSpan) throw new Error(`${url}: not organized by time (row group ${index} spans too long)`);
    return { rows: Number(group.num_rows), min, max };
  });
  return {
    url,
    byteLength,
    modified: Number.isNaN(modified) ? null : modified,
    metadata,
    groups,
    loaded: Date.now()
  };
}

async function getFile(url: string, timeColumn: string, fresh: boolean, maxSpan?: number): Promise<BulkFile> {
  const cached = files.get(url);
  if (cached && !fresh) {
    const file = await cached.catch(() => null);
    if (file && Date.now() - file.loaded < METADATA_TTL) return file;
  }
  const opened = openFile(url, timeColumn, maxSpan);
  files.set(url, opened);
  opened.catch(() => files.delete(url));
  return opened;
}

function getStations(): Promise<StationRow[]> {
  stations ??= (async () => {
    const response = await fetch(STATIONS_URL, { cache: 'no-cache', signal: AbortSignal.timeout(60_000) });
    if (!response.ok) throw new Error(`${STATIONS_URL}: HTTP ${response.status}`);
    return (await parquetReadObjects({
      file: await response.arrayBuffer(),
      compressors,
      columns: ['id', 'name', 'names', 'country', 'latitude', 'longitude', 'elevation']
    })) as StationRow[];
  })();
  stations.catch(() => (stations = null));
  return stations;
}

/**
 * Normals of the reference period from the monthly file: only station, date and NORMALS_COLUMNS
 * of the period's row groups (~10 MB for 30 years). Read a year at a time and summed up right
 * away: the period has millions of rows.
 */
function getNormals(): Promise<Map<string, StationNormals>> {
  normals ??= (async () => {
    const period = referencePeriod();
    const read = async (fresh: boolean) => {
      const file = await getFile(monthlyUrl(), DATASETS.monthly.time, fresh, DATASETS.monthly.maxSpan);
      const buffer = await asyncBufferFromUrl({ url: file.url, byteLength: file.byteLength, fetch: rangeFetch });
      const sums = new NormalsAccumulator(period);
      const years = Array.from({ length: period.end - period.start + 1 }, (_, i) => period.start + i);
      // A few years at a time: fewer round trips, but not all rows at once
      for (let i = 0; i < years.length; i += NORMALS_CONCURRENCY) {
        await Promise.all(
          years.slice(i, i + NORMALS_CONCURRENCY).map(async (year) => {
            const range = rowRange(file.groups, Date.UTC(year, 0, 1), Date.UTC(year + 1, 0, 1));
            if (!range) return;
            await parquetRead({
              file: buffer,
              metadata: file.metadata,
              compressors,
              columns: ['station', 'date', ...NORMALS_COLUMNS],
              rowStart: range[0],
              rowEnd: range[1],
              onComplete: (rows) => {
                for (const [station, time, ...values] of rows as unknown[][]) {
                  sums.add(station as string, toMs(time) ?? (time as number), values);
                }
              }
            });
          })
        );
      }
      return sums.normals();
    };
    return read(false).catch(() => read(true));
  })();
  normals.catch(() => (normals = null));
  return normals;
}

/** Rows of a year's file within [from, to) that were complete when the file was generated */
async function readRows(
  dataset: DatasetDefinition,
  year: number,
  from: number,
  to: number,
  fresh: boolean
): Promise<ObservationRow[]> {
  let file: BulkFile;
  try {
    file = await getFile(dataset.url(year), dataset.time, fresh, dataset.maxSpan);
  } catch (error) {
    // No file yet: a new year (a local day can reach into the next UTC year)
    if ((error as { status?: number }).status === 404) return [];
    throw error;
  }
  const range = rowRange(file.groups, from, to);
  if (!range) return [];
  // Later rows are model forecasts, not data of the past (a date only once it has passed)
  const latest = Math.min(file.modified ?? Infinity, Date.now());
  let data: unknown[][] = [];
  await parquetRead({
    file: await asyncBufferFromUrl({ url: file.url, byteLength: file.byteLength, fetch: rangeFetch }),
    metadata: file.metadata,
    compressors,
    columns: ['station', dataset.time, ...dataset.columns],
    rowStart: range[0],
    rowEnd: range[1],
    onComplete: (rows) => {
      data = rows as unknown[][];
    }
  });
  const rows: ObservationRow[] = [];
  for (const [station, time, ...values] of data) {
    const ms = toMs(time) ?? (time as number);
    // The map doesn't read the bulk files' *_source columns (only observations show sources):
    // keep the row layout of observations.parquet
    if (ms >= from && ms < to && dataset.end(ms) <= latest) rows.push([station, ms, null, ...values] as ObservationRow);
  }
  return rows;
}

/** Monthly rows with the anomalies (ANOMALY_COLUMNS) appended */
function withAnomalies(rows: ObservationRow[], normals: Map<string, StationNormals>): ObservationRow[] {
  const temp = 3 + MONTHLY_COLUMNS.indexOf('temp');
  const prcp = 3 + MONTHLY_COLUMNS.indexOf('prcp');
  return rows.map((row) => {
    const station = normals.get(row[0]);
    const time = row[1] as number;
    return [
      ...row,
      temperatureAnomaly(station, time, row[temp]),
      precipitationAnomaly(station, time, row[prcp])
    ] as ObservationRow;
  });
}

/** The normals as data: one row per station and calendar month, and the annual ones (normalsSteps) */
async function loadNormals(locale: string) {
  const [stationNormals, stationRows] = await Promise.all([getNormals(), getStations()]);
  const steps = normalsSteps(referencePeriod());
  const rows: ObservationRow[] = [];
  for (const [station, normals] of stationNormals) {
    steps.forEach((time, month) => {
      const values = NORMALS_COLUMNS.map((_, column) => {
        const value = month === ANNUAL ? annualNormal(normals, column) : normalOf(normals, column, month);
        return Number.isNaN(value) ? null : value;
      });
      if (values.some((value) => value !== null)) rows.push([station, time, null, ...values]);
    });
  }
  return buildObservations(rows, NORMALS_COLUMNS, stationRows, locale, Infinity, HOUR);
}

async function load(name: BulkDataset, from: number, to: number, locale: string, anomalies: boolean) {
  if (name === 'normals') return loadNormals(locale);
  const dataset = DATASETS[name];
  if (!dataset) throw new Error(`Unknown dataset: ${name}`);
  const read = async (fresh: boolean) =>
    (
      await Promise.all(yearsOf(from, to, dataset.firstYear).map((year) => readRows(dataset, year, from, to, fresh)))
    ).flat();
  const withNormals = anomalies && name === 'monthly';
  const [rows, stationRows, stationNormals] = await Promise.all([
    // The file may have been regenerated since its metadata was read, or a request failed:
    // retry once with fresh metadata
    read(false).catch(() => read(true)),
    getStations(),
    withNormals ? getNormals() : null
  ]);
  if (stationNormals) {
    return buildObservations(
      withAnomalies(rows, stationNormals),
      [...dataset.columns, ...ANOMALY_COLUMNS],
      stationRows,
      locale,
      Infinity,
      dataset.unit
    );
  }
  return buildObservations(rows, dataset.columns, stationRows, locale, Infinity, dataset.unit);
}

type Message = { id: number; dataset: BulkDataset; from: number; to: number; locale: string; anomalies?: boolean };

self.onmessage = async (event: MessageEvent<Message>) => {
  const { id, dataset, from, to, locale, anomalies } = event.data;
  try {
    const data = await load(dataset, from, to, locale ?? 'en', anomalies === true);
    self.postMessage({ id, ok: true, data }, { transfer: transferables(data) });
  } catch (error) {
    self.postMessage({ id, ok: false, error: String(error) });
  }
};
