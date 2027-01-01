/** Directory of all weather stations with the period of their data (framework-free) */
import { observedRange, type InventoryRow } from '~/utils/inventory';

export interface StationRecord {
  id: string;
  name: string;
  country: string;
  region: string | null;
  lat: number;
  lon: number;
  elevation: number | null;
  /** First and last day with measurements */
  start: string | null;
  end: string | null;
  /** Years of temperature data, reduced by the gaps */
  years: number;
  /** Reported within the last weeks */
  active: boolean;
  /** Folded names and identifiers for the search */
  text: string;
}

export interface DirectoryStation {
  id: string;
  name: string;
  names?: Record<string, string> | null;
  country: string;
  region?: string | null;
  latitude: number | null;
  longitude: number | null;
  elevation?: number | null;
  identifiers?: Record<string, string> | null;
}

/** Lower case without accents, so that "zurich" finds "Zürich" */
export const fold = (text: string): string =>
  text.normalize('NFD').replace(/\p{M}/gu, '').replace(/ß/g, 'ss').toLowerCase();

const DAY = 86_400_000;
/** Some providers deliver with a delay of some weeks */
const ACTIVE_DAYS = 45;
const TEMPERATURES = new Set(['temp', 'tmin', 'tmax']);

/** Longest temperature series of a single provider, counting only the share of days with data */
function temperatureYears(rows: InventoryRow[]): number {
  let years = 0;
  for (const row of rows) {
    if (!TEMPERATURES.has(row.parameter) || !observedRange([row])) continue;
    const span = (Date.parse(row.end) - Date.parse(row.start)) / DAY / 365.25;
    years = Math.max(years, (span * row.completeness) / 100);
  }
  return Math.round(years);
}

export function buildDirectory(
  stations: DirectoryStation[],
  inventory: InventoryRow[],
  stationIds: string[],
  locale: string,
  today: number
): StationRecord[] {
  const rows = new Map<string, InventoryRow[]>();
  inventory.forEach((row, i) => {
    const list = rows.get(stationIds[i]);
    if (list) list.push(row);
    else rows.set(stationIds[i], [row]);
  });
  return stations.flatMap((station) => {
    const { latitude: lat, longitude: lon } = station;
    if (lat === null || lon === null) return [];
    const own = rows.get(station.id) ?? [];
    const range = observedRange(own);
    const name = station.names?.[locale] || station.name;
    const names = new Set([
      name,
      station.name,
      // In all languages, also those the website isn't available in
      ...Object.values(station.names ?? {}),
      station.id,
      ...Object.values(station.identifiers ?? {})
    ]);
    return [
      {
        id: station.id,
        name,
        country: station.country,
        region: station.region ?? null,
        lat,
        lon,
        elevation: station.elevation ?? null,
        start: range?.start ?? null,
        end: range?.end ?? null,
        years: temperatureYears(own),
        active: range !== null && today - Date.parse(range.end) < ACTIVE_DAYS * DAY,
        text: fold([...names].filter(Boolean).join(' '))
      }
    ];
  });
}

/* Search and filters ----------------------------------------------------------- */

export interface Bounds {
  south: number;
  west: number;
  north: number;
  east: number;
}

export interface Filters {
  query: string;
  country: string | null;
  /** Minimum years of temperature data */
  years: number;
  active: boolean;
  bounds: Bounds | null;
}

/** The map (Web Mercator) ends there */
const MAX_LATITUDE = 85;
export const onMap = (latitude: number) => Math.max(-MAX_LATITUDE, Math.min(MAX_LATITUDE, latitude));

export const inBounds = (station: { lat: number; lon: number }, { south, west, north, east }: Bounds): boolean => {
  // Stations near the poles belong to the edge of the map
  const [lat, lon] = [onMap(station.lat), station.lon];
  if (lat < onMap(south) || lat > onMap(north)) return false;
  if (east - west >= 360) return true;
  // The map may show another copy of the world
  return west + ((((lon - west) % 360) + 360) % 360) <= east;
};

/** Without the outermost 2 % in each direction: a few remote islands don't count for a large country */
export function coreBounds(points: Array<[lat: number, lon: number]>): Bounds {
  const range = (values: number[]) => {
    const sorted = values.sort((a, b) => a - b);
    const cut = Math.floor(sorted.length * 0.02);
    return [sorted[cut], sorted[sorted.length - 1 - cut]];
  };
  const [south, north] = range(points.map(([lat]) => lat));
  const [west, east] = range(points.map(([, lon]) => lon));
  return { south, west, north, east };
}

export function filterStations(stations: StationRecord[], filters: Filters): StationRecord[] {
  const words = fold(filters.query).split(/\s+/).filter(Boolean);
  return stations.filter(
    (station) =>
      (!filters.country || station.country === filters.country) &&
      station.years >= filters.years &&
      (!filters.active || station.active) &&
      (!filters.bounds || inBounds(station, filters.bounds)) &&
      words.every((word) => station.text.includes(word))
  );
}

export const SORTS = ['years', 'name', 'elevation', 'north', 'south', 'distance'] as const;
export type Sort = (typeof SORTS)[number];

/** Distance in kilometers (haversine) */
export function distanceKm(a: { lat: number; lon: number }, b: { lat: number; lon: number }): number {
  const rad = Math.PI / 180;
  const h =
    Math.sin(((b.lat - a.lat) * rad) / 2) ** 2 +
    Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(((b.lon - a.lon) * rad) / 2) ** 2;
  return 12742 * Math.asin(Math.min(1, Math.sqrt(h)));
}

export function sortStations(
  stations: StationRecord[],
  sort: Sort,
  locale: string,
  position: { lat: number; lon: number } | null = null
): StationRecord[] {
  const collator = new Intl.Collator(locale, { sensitivity: 'base', numeric: true });
  const byName = (a: StationRecord, b: StationRecord) => collator.compare(a.name, b.name);
  const by = (value: (s: StationRecord) => number) => {
    const values = new Map(stations.map((s) => [s, value(s)]));
    return [...stations].sort((a, b) => values.get(b)! - values.get(a)! || byName(a, b));
  };
  if (sort === 'elevation')
    return by((s) => s.elevation ?? -Infinity).sort(
      (a, b) => Number(a.elevation === null) - Number(b.elevation === null)
    );
  if (sort === 'north') return by((s) => s.lat);
  if (sort === 'south') return by((s) => -s.lat);
  if (sort === 'distance' && position) return by((s) => -distanceKm(s, position));
  if (sort === 'name') return [...stations].sort(byName);
  return by((s) => s.years);
}

/** Number of stations per country, sorted by name */
export function countStations(
  stations: StationRecord[],
  nameOf: (code: string) => string,
  locale: string
): Array<{ code: string; name: string; count: number }> {
  const counts = new Map<string, number>();
  for (const { country } of stations) counts.set(country, (counts.get(country) ?? 0) + 1);
  const collator = new Intl.Collator(locale);
  return [...counts]
    .map(([code, count]) => ({ code, name: nameOf(code), count }))
    .sort((a, b) => collator.compare(a.name, b.name));
}

/** Classes of the length of a record, for the colours of the map */
export const RECORD_CLASSES = [
  { min: 100, color: '#04456f' },
  { min: 60, color: '#0678be' },
  { min: 30, color: '#4fa9dc' },
  { min: 0, color: '#8cc5e8' }
] as const;
export const INACTIVE_COLOR = '#a9b4c2';
export const recordColor = (years: number): string => RECORD_CLASSES.find(({ min }) => years >= min)!.color;
