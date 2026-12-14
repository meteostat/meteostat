import type { ObservationData } from './observations';

type Response = { id: number; ok: boolean; data?: ObservationData; error?: string };

/**
 * Bulk data sets with one row group per day (hourly, daily) or year (monthly), which the map reads
 * in parts, and the normals computed from the monthly one (which ignore the time range)
 */
export type BulkDataset = 'hourly' | 'daily' | 'monthly' | 'normals';

export interface BulkLoader {
  /**
   * Load the hourly, daily or monthly data of [from, to) (ms since epoch)
   * @param anomalies Monthly data: also compute the anomalies (tanm, panm), which needs the normals
   */
  load(dataset: BulkDataset, from: number, to: number, locale: string, anomalies?: boolean): Promise<ObservationData>;
  /** Stop the worker */
  dispose(): void;
}

/**
 * Load days of hourly, daily or monthly data in a Web Worker (browser only). The worker keeps the file
 * metadata between requests, so keep one loader while the map is open and dispose it afterwards.
 */
export function createBulkLoader(): BulkLoader {
  const worker = new Worker(new URL('./bulk.worker.ts', import.meta.url), { type: 'module' });
  const pending = new Map<number, { resolve: (data: ObservationData) => void; reject: (error: Error) => void }>();
  let next = 0;

  const failAll = (error: Error) => {
    for (const request of pending.values()) request.reject(error);
    pending.clear();
  };

  worker.onmessage = (event: MessageEvent<Response>) => {
    const request = pending.get(event.data.id);
    if (!request) return;
    pending.delete(event.data.id);
    if (event.data.ok && event.data.data) request.resolve(event.data.data);
    else request.reject(new Error(event.data.error ?? 'Loading data failed'));
  };
  worker.onerror = (event) => failAll(new Error(event.message || 'Loading data failed'));

  return {
    load(dataset, from, to, locale, anomalies = false) {
      const id = ++next;
      return new Promise((resolve, reject) => {
        pending.set(id, { resolve, reject });
        worker.postMessage({ id, dataset, from, to, locale, anomalies });
      });
    },
    dispose() {
      worker.terminate();
      failAll(new Error('Loader disposed'));
    }
  };
}
