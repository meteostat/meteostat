import { describe, expect, it } from 'vitest';
import {
  buildDirectory,
  coreBounds,
  countStations,
  distanceKm,
  filterStations,
  inBounds,
  sortStations,
  type Filters
} from './directory';

const today = Date.parse('2026-12-30');
const inventory = [
  { provider: 'ghcnd', parameter: 'tmin', start: '1926-01-01', end: '2026-12-20', completeness: 50 },
  { provider: 'metno_forecast', parameter: 'temp', start: '1800-01-01', end: '2027-01-05', completeness: 100 },
  { provider: 'isd_lite', parameter: 'temp', start: '1973-01-01', end: '2003-01-01', completeness: 100 },
  { provider: 'metno_forecast', parameter: 'temp', start: '2018-01-01', end: '2027-01-05', completeness: 100 }
];
const station = (
  id: string,
  name: string,
  country: string,
  latitude: number | null,
  elevation: number | null,
  extra = {}
) => ({
  id,
  name,
  country,
  latitude,
  longitude: 8,
  elevation,
  ...extra
});
const directory = buildDirectory(
  [
    station('06660', 'Zurich', 'CH', 47.4, 556, {
      names: { de: 'Zürich', rm: 'Turitg' },
      identifiers: { icao: 'LSZH' }
    }),
    station('00001', 'Old Town', 'DE', 50, null),
    station('00002', 'Forecast', 'DE', -10, 3),
    station('00003', 'Nowhere', 'DE', null, 3)
  ],
  inventory,
  ['06660', '06660', '00001', '00002'],
  'de',
  today
);
const all: Filters = { query: '', country: null, years: 0, active: false, bounds: null };
const ids = (list: Array<{ id: string }>) => list.map((s) => s.id);

describe('directory', () => {
  it('describes the measurements, not the forecasts', () => {
    expect(directory).toHaveLength(3);
    expect(directory[0]).toMatchObject({
      name: 'Zürich',
      start: '1926-01-01',
      end: '2026-12-20',
      years: 50,
      active: true
    });
    expect(directory[1]).toMatchObject({ years: 30, active: false });
    expect(directory[2]).toMatchObject({ start: null, years: 0, active: false });
  });

  it('finds names without accents and identifiers', () => {
    for (const query of ['zurich', 'Zürich', 'turitg', 'lszh', '0666 zü'])
      expect(ids(filterStations(directory, { ...all, query }))).toEqual(['06660']);
    expect(filterStations(directory, { ...all, query: 'zurich old' })).toEqual([]);
  });

  it('filters', () => {
    expect(ids(filterStations(directory, { ...all, country: 'DE' }))).toEqual(['00001', '00002']);
    expect(ids(filterStations(directory, { ...all, years: 30 }))).toEqual(['06660', '00001']);
    expect(ids(filterStations(directory, { ...all, active: true }))).toEqual(['06660']);
    // Another copy of the world
    expect(ids(filterStations(directory, { ...all, bounds: { south: 0, north: 60, west: 360, east: 380 } }))).toEqual([
      '06660',
      '00001'
    ]);
    expect(filterStations(directory, { ...all, bounds: { south: 0, north: 60, west: 10, east: 20 } })).toEqual([]);
  });

  it('sorts', () => {
    expect(ids(sortStations(directory, 'years', 'de'))).toEqual(['06660', '00001', '00002']);
    expect(ids(sortStations(directory, 'name', 'de'))).toEqual(['00002', '00001', '06660']);
    expect(ids(sortStations(directory, 'elevation', 'de'))).toEqual(['06660', '00002', '00001']);
    expect(ids(sortStations(directory, 'south', 'de'))).toEqual(['00002', '06660', '00001']);
    expect(ids(sortStations(directory, 'distance', 'de', { lat: 51, lon: 8 }))).toEqual(['00001', '06660', '00002']);
  });

  it('counts the stations of the countries', () => {
    expect(countStations(directory, (code) => code, 'en')).toEqual([
      { code: 'CH', name: 'CH', count: 1 },
      { code: 'DE', name: 'DE', count: 2 }
    ]);
  });

  it('measures distances', () => {
    expect(distanceKm({ lat: 50.05, lon: 8.6 }, { lat: 52.52, lon: 13.4 })).toBeCloseTo(434, -1);
  });
});

describe('inBounds', () => {
  const world = { south: -85.05, west: -400, north: 85.05, east: 400 };
  it('counts the poles as the edge of the map', () => {
    expect(inBounds({ lat: -90, lon: 0 }, world)).toBe(true);
    expect(inBounds({ lat: 88, lon: 0 }, { ...world, north: 86 })).toBe(true);
    expect(inBounds({ lat: -90, lon: 0 }, { ...world, south: -60 })).toBe(false);
  });
});

describe('coreBounds', () => {
  it('ignores a few remote stations', () => {
    const points = Array.from({ length: 100 }, (_, i): [number, number] => [30 + (i % 10), -120 + i / 2]);
    expect(coreBounds([...points, [-90, 0]])).toMatchObject({ south: 30, north: 39 });
    expect(
      coreBounds([
        [10, 20],
        [-5, 60]
      ])
    ).toEqual({ south: -5, west: 20, north: 10, east: 60 });
  });
});
