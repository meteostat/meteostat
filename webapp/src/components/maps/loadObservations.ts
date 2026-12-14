import type { ObservationData } from './observations';

/** Load the latest observations in a Web Worker (browser only) */
export function loadObservations(locale: string): Promise<ObservationData> {
  return new Promise((resolve, reject) => {
    const worker = new Worker(new URL('./observations.worker.ts', import.meta.url), { type: 'module' });
    worker.onmessage = (event: MessageEvent<{ ok: boolean; data?: ObservationData; error?: string }>) => {
      worker.terminate();
      if (event.data.ok && event.data.data) resolve(event.data.data);
      else reject(new Error(event.data.error ?? 'Loading observations failed'));
    };
    worker.onerror = (event) => {
      worker.terminate();
      reject(new Error(event.message || 'Loading observations failed'));
    };
    worker.postMessage({ locale });
  });
}
