import { afterEach, describe, expect, it, vi } from 'vitest';
import { API, cachedJson, fetchReference, fetchAnnual, isStationId, seriesUrl, stationLabel } from './meteostat';
import type { ApiError } from './api';

const POINT = { station: null, lat: 52.52, lon: 13.405, elevation: 34.4 };

describe('seriesUrl', () => {
  it('uses the station if there is one', () => {
    expect(seriesUrl('hourly', { ...POINT, station: '10382' })).toBe(`${API}/stations/10382/hourly`);
  });

  it('uses the coordinates and elevation of places', () => {
    expect(seriesUrl('daily', POINT)).toBe(`${API}/point/daily?lat=52.52&lon=13.405&elevation=34`);
    expect(seriesUrl('daily', { ...POINT, elevation: null })).toBe(`${API}/point/daily?lat=52.52&lon=13.405`);
    expect(seriesUrl('daily', { ...POINT, elevation: 0 })).toContain('&elevation=0');
  });

  it('adds the options', () => {
    const url = seriesUrl(
      'hourly',
      { ...POINT, station: '10382' },
      {
        start: '2024-01-01',
        end: '2024-01-02',
        timezone: 'Europe/Berlin',
        parameters: ['temp', 'prcp'],
        imperial: true,
        model: false
      }
    );
    expect(Object.fromEntries(new URL(url).searchParams)).toEqual({
      start: '2024-01-01',
      end: '2024-01-02',
      timezone: 'Europe/Berlin',
      parameters: 'temp,prcp',
      units: 'imperial',
      model: 'false'
    });
    // Defaults of the API are left out, so that responses are shared in caches
    expect(seriesUrl('annual', { ...POINT, station: '10382' }, { imperial: false, model: true })).toBe(
      `${API}/stations/10382/annual`
    );
  });
});

describe('climate analysis', () => {
  afterEach(() => vi.unstubAllGlobals());
  const answer = (data: unknown) => {
    const fetch = vi.fn(async (_url: string) => new Response(JSON.stringify({ data })));
    vi.stubGlobal('fetch', fetch);
    return fetch;
  };

  it('compares with the normals on request', () => {
    expect(seriesUrl('monthly', { ...POINT, station: '10382' }, { anomalies: true })).toContain(
      'monthly?anomalies=true'
    );
  });

  it('requests trends for stations only', async () => {
    const fetch = answer([]);
    await fetchAnnual(POINT);
    await fetchAnnual({ ...POINT, station: '10382' }, { start: 1970, parameters: ['temp'] });
    expect(fetch.mock.calls.map(([url]) => url)).toEqual([
      `${API}/point/annual?lat=52.52&lon=13.405&elevation=34`,
      `${API}/stations/10382/annual?start=1970&parameters=temp&trends=true`
    ]);
  });

  it('looks up the reference station of places and stations', async () => {
    const fetch = answer(null);
    expect(await fetchReference(POINT)).toBeNull();
    await fetchReference({ ...POINT, station: '10383' });
    expect(fetch.mock.calls.map(([url]) => url)).toEqual([
      `${API}/app/reference?lat=52.52&lon=13.405&elevation=34`,
      `${API}/app/reference?station=10383`
    ]);
  });
});

describe('cachedJson', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('loads a URL once', async () => {
    const fetch = vi.fn(async () => new Response('{"data": 1}'));
    vi.stubGlobal('fetch', fetch);
    const [a, b] = await Promise.all([cachedJson('https://example.com/a'), cachedJson('https://example.com/a')]);
    expect(a).toEqual({ data: 1 });
    expect(b).toBe(a);
    expect(fetch).toHaveBeenCalledTimes(1);
  });

  it('repeats failed requests', async () => {
    const fetch = vi
      .fn()
      .mockResolvedValueOnce(new Response('', { status: 500 }))
      .mockResolvedValue(new Response('{}'));
    vi.stubGlobal('fetch', fetch);
    await expect(cachedJson('https://example.com/b')).rejects.toMatchObject({ status: 500 });
    await expect(cachedJson('https://example.com/b')).resolves.toEqual({});
  });
});

describe('busy API', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.useRealTimers();
  });

  it('sends three requests for points at a time', async () => {
    let [active, most] = [0, 0];
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => {
        most = Math.max(most, ++active);
        await new Promise((resolve) => setTimeout(resolve, 2));
        active--;
        return url.endsWith('=1') ? new Response('', { status: 400 }) : new Response('{}');
      })
    );
    const results = await Promise.allSettled(
      Array.from({ length: 9 }, (_, i) => cachedJson(`${API}/point/daily?lat=${i}`))
    );
    expect(most).toBe(3);
    expect(results.filter(({ status }) => status === 'fulfilled')).toHaveLength(8);
  });

  it('repeats rejected requests, but not for ever', async () => {
    vi.useFakeTimers();
    const busy = () => new Response('', { status: 429 });
    const fetch = vi
      .fn()
      .mockImplementationOnce(async () => busy())
      .mockImplementation(async () => new Response('{}'));
    vi.stubGlobal('fetch', fetch);
    const request = cachedJson('https://example.com/busy');
    await vi.advanceTimersByTimeAsync(1000);
    await expect(request).resolves.toEqual({});

    fetch.mockImplementation(async () => busy());
    const failed = expect(cachedJson('https://example.com/limit')).rejects.toMatchObject({ status: 429 });
    await vi.advanceTimersByTimeAsync(7000);
    await failed;
    expect(fetch).toHaveBeenCalledTimes(6);
  });

  it('does not repeat requests over the hourly or daily limit', async () => {
    const fetch = vi.fn(async () => new Response('', { status: 429, headers: { 'retry-after': '1500' } }));
    vi.stubGlobal('fetch', fetch);
    const error = (await cachedJson('https://example.com/quota').catch((e) => e)) as ApiError;
    expect(error.status).toBe(429);
    expect(Math.round((error.retryAt! - Date.now()) / 1000)).toBe(1500);
    expect(fetch).toHaveBeenCalledTimes(1);
  });

  it('makes room at once if a request is aborted before it is repeated', async () => {
    const fetch = vi.fn(async (url: string) =>
      url.includes('busy') ? new Response('', { status: 429 }) : new Response('{}')
    );
    vi.stubGlobal('fetch', fetch);
    const controller = new AbortController();
    const outdated = [1, 2, 3].map((i) =>
      cachedJson(`${API}/point/daily?busy=${i}`, controller.signal).catch((e) => e)
    );
    await new Promise((resolve) => setTimeout(resolve, 20));
    controller.abort();
    await expect(cachedJson(`${API}/point/daily?new`)).resolves.toEqual({});
    expect((await Promise.all(outdated)).map((e) => (e as Error).name)).toEqual(Array(3).fill('AbortError'));
  });
});

describe('stations', () => {
  it('picks the name in the language', () => {
    const station = { name: 'Frankfurt Airport', names: { de: 'Frankfurt Flughafen' } };
    expect(stationLabel(station, 'de')).toBe('Frankfurt Flughafen');
    expect(stationLabel(station, 'fr')).toBe('Frankfurt Airport');
  });

  it('accepts five letters or digits as station ID', () => {
    expect(isStationId('10637')).toBe(true);
    expect(isStationId('ETNB0')).toBe(true);
    for (const id of ['1063', '106377', '10 37', '../..', '', null, undefined, ['10637']])
      expect(isStationId(id)).toBe(false);
  });
});

describe('outdated requests', () => {
  const pending = () => {
    const aborted: string[] = [];
    const fetched: string[] = [];
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string, { signal }: RequestInit) => {
        fetched.push(url.split('=')[1]);
        return new Promise((_, reject) =>
          signal!.addEventListener('abort', () => {
            aborted.push(url.split('=')[1]);
            reject(signal!.reason);
          })
        );
      })
    );
    return { aborted, fetched };
  };
  const settle = () => new Promise((resolve) => setTimeout(resolve));

  it('make room for the current one', async () => {
    const { aborted, fetched } = pending();
    const controllers = Array.from({ length: 5 }, () => new AbortController());
    const requests = controllers.map(({ signal }, i) => cachedJson(`${API}/point/hourly?lat=${i}`, signal));
    requests.forEach((request) => request.catch(() => {}));
    expect(fetched).toEqual(['0', '1', '2']);
    controllers.slice(0, 4).forEach((controller) => controller.abort());
    await settle();
    expect(aborted).toEqual(['0', '1', '2']);
    // The fourth never started
    expect(fetched).toEqual(['0', '1', '2', '4']);
    controllers[4].abort();
    await settle();
  });

  it('go on if something else needs the response', async () => {
    const { aborted, fetched } = pending();
    const [a, b] = [new AbortController(), new AbortController()];
    for (const { signal } of [a, b]) cachedJson('https://example.com/shared?x=1', signal).catch(() => {});
    expect(fetched).toEqual(['1']);
    a.abort();
    expect(aborted).toEqual([]);
    b.abort();
    expect(aborted).toEqual(['1']);
    // And can be repeated right away
    cachedJson('https://example.com/shared?x=1').catch(() => {});
    expect(fetched).toEqual(['1', '1']);
  });
});
