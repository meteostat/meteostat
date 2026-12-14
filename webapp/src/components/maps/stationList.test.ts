import { describe, expect, it } from 'vitest';
import { nextSort, pointsInBounds, searchPoints, sortPoints, DEFAULT_SORT } from './stationList';
import type { MapPoint } from './observations';

const point = (id: string, lat: number, lon: number, value: number, elevation: number | null = 0): MapPoint => ({
  station: { index: 0, id, name: id, country: 'DE', lat, lon, elevation },
  value,
  time: 0
});

const ids = (points: MapPoint[]) => points.map((item) => item.station.id);

describe('pointsInBounds', () => {
  const points = [point('Berlin', 52.5, 13.4, 5), point('Tokyo', 35.7, 139.7, 12), point('Fiji', -17.8, 178.4, 27)];

  it('keeps the stations in the view', () => {
    expect(ids(pointsInBounds(points, { south: 40, west: 0, north: 60, east: 20 }))).toEqual(['Berlin']);
  });

  it('handles views across the antimeridian and on world copies', () => {
    expect(ids(pointsInBounds(points, { south: -30, west: 170, north: 0, east: 190 }))).toEqual(['Fiji']);
    expect(ids(pointsInBounds(points, { south: 40, west: 340, north: 60, east: 380 }))).toEqual(['Berlin']);
    expect(ids(pointsInBounds(points, { south: 30, west: -230, north: 40, east: -210 }))).toEqual(['Tokyo']);
  });

  it('keeps every longitude when the view spans the world', () => {
    expect(ids(pointsInBounds(points, { south: -85, west: -300, north: 85, east: 300 }))).toHaveLength(3);
  });
});

describe('sortPoints', () => {
  const points = [point('b', 0, 0, 5, 300), point('a', 0, 0, 5, null), point('c', 0, 0, -2, 10)];

  it('sorts by value, ties by name', () => {
    expect(ids(sortPoints(points, DEFAULT_SORT))).toEqual(['a', 'b', 'c']);
    expect(ids(sortPoints(points, { key: 'value', direction: 'asc' }))).toEqual(['c', 'a', 'b']);
  });

  it('sorts by name', () => {
    expect(ids(sortPoints(points, { key: 'name', direction: 'desc' }))).toEqual(['c', 'b', 'a']);
  });

  it('puts stations without an elevation last', () => {
    expect(ids(sortPoints(points, { key: 'elevation', direction: 'desc' }))).toEqual(['b', 'c', 'a']);
    expect(ids(sortPoints(points, { key: 'elevation', direction: 'asc' }))).toEqual(['c', 'b', 'a']);
  });

  it('does not change the input', () => {
    sortPoints(points, { key: 'name', direction: 'asc' });
    expect(ids(points)).toEqual(['b', 'a', 'c']);
  });
});

describe('nextSort', () => {
  it('toggles the direction of the current column', () => {
    expect(nextSort({ key: 'value', direction: 'desc' }, 'value')).toEqual({ key: 'value', direction: 'asc' });
  });

  it('starts names A to Z and numbers high to low', () => {
    expect(nextSort(DEFAULT_SORT, 'name')).toEqual({ key: 'name', direction: 'asc' });
    expect(nextSort({ key: 'name', direction: 'asc' }, 'elevation')).toEqual({ key: 'elevation', direction: 'desc' });
  });
});

describe('searchPoints', () => {
  const points = [point('São Paulo / Mirante', 0, 0, 1), point('Paris-Orly', 0, 0, 1), point('Berlin', 0, 0, 1)];

  it('finds names regardless of case and accents', () => {
    expect(ids(searchPoints(points, 'sao'))).toEqual(['São Paulo / Mirante']);
    expect(ids(searchPoints(points, 'PARIS'))).toEqual(['Paris-Orly']);
  });

  it('needs every word, in any order', () => {
    expect(ids(searchPoints(points, 'mirante paulo'))).toEqual(['São Paulo / Mirante']);
    expect(ids(searchPoints(points, 'paris berlin'))).toEqual([]);
  });

  it('keeps everything without a query', () => {
    expect(searchPoints(points, '  ')).toBe(points);
  });
});
