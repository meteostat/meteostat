/**
 * Stations in the current map view as a sortable list (e.g. to find the warmest or coldest ones)
 */
import type { MapPoint } from './observations';

/** Visible area of the map; west and east may exceed ±180° (Leaflet's world copies) */
export interface MapBounds {
  south: number;
  west: number;
  north: number;
  east: number;
}

export type StationSortKey = 'name' | 'elevation' | 'value';
export type SortDirection = 'asc' | 'desc';

export interface StationSort {
  key: StationSortKey;
  direction: SortDirection;
}

/** Most useful first: the highest values */
export const DEFAULT_SORT: StationSort = { key: 'value', direction: 'desc' };

/** Points whose station is inside the bounds */
export function pointsInBounds(points: MapPoint[], bounds: MapBounds): MapPoint[] {
  const { south, west, north, east } = bounds;
  const world = east - west >= 360;
  return points.filter(({ station }) => {
    if (station.lat < south || station.lat > north) return false;
    if (world) return true;
    // Longitude on the world copy that starts at the west edge
    const lon = west + ((((station.lon - west) % 360) + 360) % 360);
    return lon <= east;
  });
}

/**
 * Sorted copy of the points. Stations without an elevation go last in either direction; ties
 * are sorted by name, so the order doesn't jump between time steps.
 */
export function sortPoints(points: MapPoint[], sort: StationSort, locale?: string): MapPoint[] {
  const sign = sort.direction === 'asc' ? 1 : -1;
  const collator = new Intl.Collator(locale, { sensitivity: 'base' });
  const byName = (a: MapPoint, b: MapPoint) => collator.compare(a.station.name, b.station.name);
  return [...points].sort((a, b) => {
    if (sort.key === 'name') return sign * byName(a, b);
    if (sort.key === 'elevation') {
      const x = a.station.elevation;
      const y = b.station.elevation;
      if (x === null || y === null) return x === y ? byName(a, b) : x === null ? 1 : -1;
      return sign * (x - y) || byName(a, b);
    }
    return sign * (a.value - b.value) || byName(a, b);
  });
}

/** Clicking a column: the other direction for the current one, else its natural first direction */
export function nextSort(current: StationSort, key: StationSortKey): StationSort {
  if (current.key === key) return { key, direction: current.direction === 'asc' ? 'desc' : 'asc' };
  return { key, direction: key === 'name' ? 'asc' : 'desc' };
}

/** Lower case without accents, so "sao" finds "São Paulo" */
const fold = (text: string): string =>
  text
    .normalize('NFD')
    .replace(/\p{M}/gu, '')
    .toLowerCase();

/** Points whose station name (or ID) contains every word of the query */
export function searchPoints(points: MapPoint[], query: string): MapPoint[] {
  const words = fold(query).split(/\s+/).filter(Boolean);
  if (!words.length) return points;
  return points.filter(({ station }) => {
    const text = `${fold(station.name)} ${station.id.toLowerCase()}`;
    return words.every((word) => text.includes(word));
  });
}
