/**
 * Web Worker: downloads and parses observations.parquet and stations.parquet off the main
 * thread (a few MB, ~600k rows) and posts the observation series per station and parameter.
 *
 * Message in:  { locale: string }
 * Message out: { ok: true, data: ObservationData } | { ok: false, error: string }
 */
import { parquetRead, parquetReadObjects } from 'hyparquet';
import { compressors } from 'hyparquet-compressors';
import { OBSERVATION_COLUMNS } from './parameters';
import { buildObservations, transferables, type ObservationRow, type StationRow } from './observations';

const OBSERVATIONS_URL = 'https://data.meteostat.net/observations.parquet';
const STATIONS_URL = 'https://data.meteostat.net/stations.parquet';

/** Observations may be a little newer than the file's Last-Modified time (clock differences) */
const FUTURE_TOLERANCE = 10 * 60 * 1000;

async function download(url: string): Promise<{ buffer: ArrayBuffer; modified: number | null }> {
  // Revalidate (ETag) instead of using a cached copy: the file changes every few minutes, but
  // the server allows caching it for longer
  const response = await fetch(url, { cache: 'no-cache', signal: AbortSignal.timeout(60_000) });
  if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
  const modified = Date.parse(response.headers.get('last-modified') ?? '');
  return { buffer: await response.arrayBuffer(), modified: Number.isNaN(modified) ? null : modified };
}

async function load(locale: string) {
  const [observations, stationsFile] = await Promise.all([download(OBSERVATIONS_URL), download(STATIONS_URL)]);
  // Observations can't be newer than the file: rows with a later time are errors in the source data.
  // Last-Modified doesn't depend on the visitor's clock; Date.now() is the fallback.
  const latest = (observations.modified ?? Date.now()) + FUTURE_TOLERANCE;

  let rows: ObservationRow[] = [];
  await parquetRead({
    file: observations.buffer,
    compressors,
    columns: ['station', 'time', 'source', ...OBSERVATION_COLUMNS],
    onComplete: (data) => {
      rows = data as ObservationRow[];
    }
  });

  const stations = (await parquetReadObjects({
    file: stationsFile.buffer,
    compressors,
    columns: ['id', 'name', 'names', 'country', 'latitude', 'longitude', 'elevation']
  })) as StationRow[];

  return buildObservations(rows, OBSERVATION_COLUMNS, stations, locale, latest);
}

self.onmessage = async (event: MessageEvent<{ locale: string }>) => {
  try {
    const data = await load(event.data?.locale ?? 'en');
    // Hand the typed arrays over instead of copying them
    self.postMessage({ ok: true, data }, { transfer: transferables(data) });
  } catch (error) {
    self.postMessage({ ok: false, error: String(error) });
  }
};
