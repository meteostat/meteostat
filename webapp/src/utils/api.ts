/**
 * JSON requests to the Meteostat API that always settle: a request that hangs is aborted
 * after a timeout, and HTTP errors and invalid JSON are thrown like network errors, so
 * callers can end their loading state and offer a retry.
 */

export type ApiErrorKind = 'timeout' | 'network' | 'http' | 'parse';

export class ApiError extends Error {
  constructor(
    readonly kind: ApiErrorKind,
    readonly status?: number,
    /** When the request may be repeated (ms since 1970), if the API says so */
    readonly retryAt?: number
  ) {
    super(status ? `API request failed (${kind} ${status})` : `API request failed (${kind})`);
    this.name = 'ApiError';
  }
}

/** `Retry-After` of a response in seconds (the API doesn't send dates) */
function retryTime(response: Response): number | undefined {
  const seconds = Number(response.headers.get('retry-after') ?? NaN);
  return Number.isFinite(seconds) ? Date.now() + seconds * 1000 : undefined;
}

/** Default time a request (including reading the body) may take before it's aborted */
export const API_TIMEOUT = 20_000;

export async function fetchJson<T = any>(
  url: string,
  { timeout = API_TIMEOUT, signal, ...init }: RequestInit & { timeout?: number } = {}
): Promise<T> {
  const controller = new AbortController();
  let timedOut = false;
  const timer = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeout);
  // A caller's signal (e.g. on route change) aborts the request too
  const abort = () => controller.abort(signal?.reason);
  if (signal?.aborted) abort();
  else signal?.addEventListener('abort', abort, { once: true });

  /** Aborted by the caller: rethrow the abort reason, not an ApiError */
  const failure = (kind: ApiErrorKind, status?: number) =>
    signal?.aborted && !timedOut
      ? (signal.reason ?? new DOMException('Aborted', 'AbortError'))
      : new ApiError(timedOut ? 'timeout' : kind, status);

  try {
    let response: Response;
    try {
      response = await fetch(url, { ...init, signal: controller.signal });
    } catch {
      throw failure('network');
    }
    if (!response.ok) throw new ApiError('http', response.status, retryTime(response));
    try {
      return (await response.json()) as T;
    } catch {
      throw failure('parse', response.status);
    }
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener('abort', abort);
  }
}
