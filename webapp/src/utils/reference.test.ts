import { beforeEach, describe, expect, it, vi } from 'vitest';
import { effectiveDistance, findReference, score } from './reference';
import * as api from './meteostat';
import type { Row } from './meteostat';

const annual = (from: number, to: number): Row[] =>
  Array.from({ length: to - from + 1 }, (_, i) => ({ time: String(from + i), temp: 10 }));

describe('score', () => {
  it('needs 30 years and the current normals', () => {
    expect(score(annual(2000, 2025), 1, 2024)).toBeNull();
    expect(score(annual(1900, 1990), 1, 2024)).toBeNull();
    expect(score(annual(1996, 2025), 0, 2024)).toBe(30);
  });

  it('needs recent measurements', () => {
    expect(score(annual(1950, 2023), 1, 2024)).toBeNull();
    expect(score(annual(1950, 2024), 1, 2024)).not.toBeNull();
  });

  it('weighs length against distance', () => {
    expect(score(annual(1900, 2025), 10, 2024)!).toBeGreaterThan(score(annual(1950, 2025), 1, 2024)!);
    expect(score(annual(1945, 2025), 60, 2024)!).toBeLessThan(score(annual(1950, 2025), 1, 2024)!);
  });

  it('counts elevation differences as distance', () => {
    expect(effectiveDistance({ distance: 5000, elevation: 300 }, 100)).toBe(25);
    expect(effectiveDistance({ distance: 5000, elevation: null }, 100)).toBe(5);
    expect(effectiveDistance({ distance: 5000, elevation: 300 }, null)).toBe(5);
  });
});

describe('findReference', () => {
  const PLACE = { station: null, lat: 47.27, lon: 11.39, elevation: 577 };
  const station = (id: string, distance: number, elevation: number) =>
    ({
      id,
      name: id,
      names: { de: `${id} (de)` },
      distance,
      elevation,
      latitude: 47,
      longitude: 11
    }) as unknown as api.Station;
  const records: Record<string, Row[]> = {
    CLOSE: annual(2010, 2025),
    AIRPO: annual(1951, 2025),
    PEAK0: annual(1900, 2025),
    GONE0: annual(1900, 2025)
  };

  beforeEach(() => {
    vi.spyOn(api, 'fetchNearby').mockResolvedValue([
      station('CLOSE', 1000, 580),
      station('GONE0', 2000, 580),
      station('AIRPO', 4000, 579),
      station('PEAK0', 8000, 2247)
    ]);
    vi.spyOn(api, 'fetchSeries').mockImplementation(async (_, source) =>
      source.station
        ? ({ meta: {}, data: records[source.station] } as unknown as api.Series)
        : ({ meta: { stations: ['CLOSE', 'AIRPO', 'PEAK0'].map((id) => ({ id })) }, data: [] } as unknown as api.Series)
    );
  });

  it('picks an active station with a long record at a similar elevation', async () => {
    expect(await findReference(PLACE, 'de', new Date(2026, 6, 1))).toEqual({
      id: 'AIRPO',
      name: 'AIRPO (de)',
      distance: 4000,
      elevation: 579
    });
  });

  it('leaves out a given station', async () => {
    expect(await findReference(PLACE, 'de', new Date(2026, 6, 1), 'AIRPO')).toBeNull();
  });

  it('finds none if no record is long enough', async () => {
    vi.spyOn(api, 'fetchNearby').mockResolvedValue([station('CLOSE', 1000, 580)]);
    expect(await findReference(PLACE, 'de', new Date(2026, 6, 1))).toBeNull();
  });
});
