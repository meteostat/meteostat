/**
 * Map view (center and zoom) in the URL: ?lat=50.11&lon=8.68&zoom=7
 */

export interface MapView {
  lat: number;
  lon: number;
  zoom: number;
}

export const MIN_ZOOM = 2;
/** Regional view: the map shows weather stations, not street-level detail */
export const MAX_ZOOM = 10;
/** No tiles beyond ±85° */
const MAX_LAT = 85;

export const DEFAULT_VIEW: MapView = { lat: 35, lon: 10, zoom: 3 };

type Query = Record<string, unknown>;

const number = (value: unknown): number | null => {
  const raw = Array.isArray(value) ? value[0] : value;
  if (typeof raw !== 'string' || raw.trim() === '') return null;
  const parsed = Number(raw);
  return Number.isFinite(parsed) ? parsed : null;
};

/** Wrap a longitude into [-180, 180) */
export const wrapLon = (lon: number): number =>
  // Values in range stay exact (the modulo adds floating-point noise)
  lon >= -180 && lon < 180 ? lon : ((((lon + 180) % 360) + 360) % 360) - 180;

/** Decimal places that resolve about a pixel at a zoom level (more when zoomed in) */
const decimals = (zoom: number): number => Math.min(5, Math.max(1, Math.ceil((zoom * Math.LN2) / Math.LN10)));

const round = (value: number, digits: number): number => Number(value.toFixed(digits)) || 0;

/** View from the URL query; missing or invalid values fall back to the default view */
export function parseView(query: Query): MapView {
  const lat = number(query.lat);
  const lon = number(query.lon);
  const zoom = number(query.zoom);
  const valid = lat !== null && lon !== null;
  return {
    lat: valid ? Math.min(MAX_LAT, Math.max(-MAX_LAT, lat)) : DEFAULT_VIEW.lat,
    lon: valid ? wrapLon(lon) : DEFAULT_VIEW.lon,
    zoom: zoom === null ? DEFAULT_VIEW.zoom : Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, Math.round(zoom)))
  };
}

/** Query parameters for a view, rounded to what's visible at its zoom level */
export function viewQuery(view: MapView): { lat: string; lon: string; zoom: string } {
  const zoom = Math.round(view.zoom);
  const digits = decimals(zoom);
  return {
    lat: String(round(view.lat, digits)),
    lon: String(round(wrapLon(view.lon), digits)),
    zoom: String(zoom)
  };
}

/** Whether two views show the same in the URL */
export function sameView(a: MapView, b: MapView): boolean {
  const qa = viewQuery(a);
  const qb = viewQuery(b);
  return qa.lat === qb.lat && qa.lon === qb.lon && qa.zoom === qb.zoom;
}

/** A highlighted location (pin), e.g. of a weather station or place: ?marker=50.11,8.68 */
export interface MapMarker {
  lat: number;
  lon: number;
}

/** Marker from the URL query; null if missing or invalid */
export function parseMarker(query: Query): MapMarker | null {
  const raw = Array.isArray(query.marker) ? query.marker[0] : query.marker;
  if (typeof raw !== 'string') return null;
  const parts = raw.split(',');
  if (parts.length !== 2) return null;
  const [lat, lon] = parts.map((part) => number(part));
  if (lat === null || lon === null || Math.abs(lat) > 90 || Math.abs(lon) > 180) return null;
  return { lat, lon };
}

/** Weather map query for a location: centered on it, with a marker (zoom: regional view) */
export function locationQuery(lat: number, lon: number, zoom = 8): Record<string, string> {
  return { ...viewQuery({ lat, lon, zoom }), marker: `${round(lat, 5)},${round(wrapLon(lon), 5)}` };
}
