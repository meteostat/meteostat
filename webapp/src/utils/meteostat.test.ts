import { afterEach, describe, expect, it, vi } from 'vitest';
import { API, cachedJson, fetchReference, fetchTrends, isStationId, seriesUrl, stationLabel } from './meteostat';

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
    expect(seriesUrl('monthly', { ...POINT, station: '10382' }, { normals: true })).toContain('monthly?normals=true');
    expect(seriesUrl('normals', { ...POINT, station: '10382' }, { latest: true })).toContain('normals?latest=true');
  });

  it('looks up trends for stations only', async () => {
    const fetch = answer([{ parameter: 'temp' }]);
    expect(await fetchTrends(POINT, {})).toEqual([]);
    expect(fetch).not.toHaveBeenCalled();
    expect(await fetchTrends({ ...POINT, station: '10382' }, { start: 1970, parameters: ['temp'] })).toHaveLength(1);
    expect(fetch.mock.calls[0][0]).toBe(`${API}/stations/10382/trends?start=1970&parameters=temp`);
  });

  it('looks up the reference station of places and stations', async () => {
    const fetch = answer(null);
    expect(await fetchReference(POINT)).toBeNull();
    await fetchReference({ ...POINT, station: '10383' });
    expect(fetch.mock.calls.map(([url]) => url)).toEqual([
      `${API}/point/reference?lat=52.52&lon=13.405&elevation=34`,
      `${API}/stations/10383/reference`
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
