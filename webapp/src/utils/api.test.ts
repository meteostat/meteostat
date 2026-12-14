import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError, fetchJson } from './api';

/** fetch that never settles until its signal aborts */
function hangingFetch() {
  vi.stubGlobal(
    'fetch',
    vi.fn(
      (_url: string, init: RequestInit) =>
        new Promise((_resolve, reject) => {
          const abort = () => reject(new DOMException('Aborted', 'AbortError'));
          if (init.signal?.aborted) abort();
          init.signal?.addEventListener('abort', abort);
        })
    )
  );
}

afterEach(() => vi.unstubAllGlobals());

describe('fetchJson', () => {
  it('reports a timeout when the request hangs', async () => {
    hangingFetch();
    const error = await fetchJson('/x', { timeout: 10 }).catch((e) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error.kind).toBe('timeout');
  });

  it('lets the caller cancel without reporting a timeout', async () => {
    hangingFetch();
    const controller = new AbortController();
    const request = fetchJson('/x', { timeout: 10_000, signal: controller.signal }).catch((e) => e);
    controller.abort();
    const error = await request;
    expect(error).not.toBeInstanceOf(ApiError);
    expect(error.name).toBe('AbortError');
  });

  it('rejects at once with an already aborted signal', async () => {
    hangingFetch();
    const error = await fetchJson('/x', { signal: AbortSignal.abort() }).catch((e) => e);
    expect(error.name).toBe('AbortError');
  });
});
