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
  return parquetReadObjects({ file: await response.arrayBuffer(), compressors, columns });
}

const isoDate = (value: unknown): string => (value instanceof Date ? value.toISOString() : String(value)).slice(0, 10);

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
    const rows = inventory.map((row) => ({
      ...row,
      start: isoDate(row.start),
      end: isoDate(row.end),
      completeness: Number(row.completeness)
    })) as unknown as InventoryRow[];
    const ids = inventory.map((row) => row.station as string);
    const data = buildDirectory(stations as unknown as DirectoryStation[], rows, ids, event.data.locale, Date.now());
    self.postMessage({ ok: true, data });
  } catch (error) {
    self.postMessage({ ok: false, error: String(error) });
  }
};
