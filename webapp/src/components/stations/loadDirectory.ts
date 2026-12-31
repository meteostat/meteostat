import type { StationRecord } from './directory';

let directory: Promise<StationRecord[]> | null = null;

/** All stations, read in a Web Worker (browser only) and kept until the page is reloaded */
export function loadDirectory(locale: string): Promise<StationRecord[]> {
  directory ??= new Promise<StationRecord[]>((resolve, reject) => {
    const worker = new Worker(new URL('./directory.worker.ts', import.meta.url), { type: 'module' });
    worker.onmessage = ({ data }: MessageEvent<{ ok: boolean; data?: StationRecord[]; error?: string }>) => {
      worker.terminate();
      if (data.ok && data.data) resolve(data.data);
      else reject(new Error(data.error ?? 'Loading the stations failed'));
    };
    worker.onerror = (event) => {
      worker.terminate();
      reject(new Error(event.message || 'Loading the stations failed'));
    };
    worker.postMessage({ locale });
  }).catch((error) => {
    // Can be tried again
    directory = null;
    throw error;
  });
  return directory;
}
