/**
 * Web Worker: downloads stations.parquet and inventory.parquet and posts the directory.
 *
 * Message in:  { locale: string }
 * Message out: { ok: true, data: StationRecord[] } | { ok: false, error: string }
 */
import { parquetReadObjects } from 'hyparquet';
import { compressors } from 'hyparquet-compressors';
import type { InventoryRow } from '~/utils/inventory';
import { buildDirectory, type DirectoryStation } from './directory';

const BASE_URL = 'https://data.meteostat.net';

async function read(file: string, columns: string[]): Promise<Array<Record<string, any>>> {
  const response = await fetch(`${BASE_URL}/${file}`, { signal: AbortSignal.timeout(60_000) });
  if (!response.ok) throw new Error(`${file}: HTTP ${response.status}`);
  return parquetReadObjects({ file: await response.arrayBuffer(), compressors, columns, parsers: { dateFromDays } });
}

/** Dates as YYYY-MM-DD. The inventory has 1.5 million, but only some thousand different ones */
const dates = new Map<number, string>();
function dateFromDays(days: number): any {
  let date = dates.get(days);
  if (date === undefined) {
    date = new Date(days * 86_400_000).toISOString().slice(0, 10);
    dates.set(days, date);
  }
  return date;
}

self.onmessage = async (event: MessageEvent<{ locale: string }>) => {
  try {
    const [stations, inventory] = await Promise.all([
      read('stations.parquet', [
        'id',
        'name',
        'names',
        'country',
        'region',
        'latitude',
        'longitude',
        'elevation',
        'identifiers'
      ]),
      read('inventory.parquet', ['station', 'provider', 'parameter', 'start', 'end', 'completeness'])
    ]);
    const ids = inventory.map((row) => row.station as string);
    const data = buildDirectory(
      stations as unknown as DirectoryStation[],
      inventory as unknown as InventoryRow[],
      ids,
      event.data.locale,
      Date.now()
    );
    self.postMessage({ ok: true, data });
  } catch (error) {
    self.postMessage({ ok: false, error: String(error) });
  }
};
