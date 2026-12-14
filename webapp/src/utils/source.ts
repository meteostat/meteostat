/**
 * Where a dashboard's data comes from: a single weather station (its own measurements), or a
 * geographic point (Meteostat Point data, interpolated from nearby stations).
 */

export type Endpoint = 'hourly' | 'daily' | 'normals';

export interface Point {
  lat: number;
  lon: number;
  /** Elevation in meters; improves the elevation adjustment of the interpolation */
  alt?: number | null;
}

/**
 * URL of a station's data, or of a point's interpolated data if no station is given.
 * Query parameters like the date range or units are appended by the caller.
 */
export function sourceUrl(api: string, endpoint: Endpoint, station: string | null, point: Point): string {
  if (station) {
    return `${api}/app/proxy/stations/${endpoint}?station=${encodeURIComponent(station)}`;
  }
  let url = `${api}/app/proxy/point/${endpoint}?lat=${point.lat}&lon=${point.lon}`;
  if (point.alt !== null && point.alt !== undefined && Number.isFinite(point.alt)) {
    url += `&alt=${Math.round(point.alt)}`;
  }
  return url;
}

/** Weather station IDs (Meteostat IDs have five characters) */
export function isStationId(id: unknown): id is string {
  return typeof id === 'string' && /^[A-Za-z0-9]{5}$/.test(id);
}
