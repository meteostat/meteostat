/**
 * Reference station of a place, for comparisons over time.
 *
 * Data of a location is interpolated from its nearby stations, and which of them have data changes
 * over the decades. That's fine for a day or an average, but these changes look like warming or
 * cooling in a long series. Anomalies, ranks and trends of a place therefore use the data of a
 * single nearby station with a long record.
 */
import { covers, known, yearValues } from './climate';
import { fetchNearby, fetchSeries, stationLabel, type Row, type Source, type Station } from './meteostat';

export interface ReferenceStation {
  id: string;
  name: string;
  /** Distance from the place in meters */
  distance: number;
  elevation: number | null;
}

/** How many stations are compared */
const CANDIDATES = 6;
/** Years needed for trends */
const MIN_YEARS = 30;
/** A station much higher or lower than the place has another climate */
const MAX_ELEVATION_DIFFERENCE = 500;

/** Distance in km, with 100 m of elevation difference counting as 10 km */
export function effectiveDistance(station: Pick<Station, 'distance' | 'elevation'>, elevation?: number | null): number {
  const km = (station.distance ?? 0) / 1000;
  if (typeof elevation !== 'number' || station.elevation === null) return km;
  return km + Math.abs(station.elevation - elevation) / 10;
}

/**
 * Longer records are better, closer stations as well: 2 km are worth a year. Null if not suitable,
 * also without a value `since` this year
 */
export function score(rows: Row[], distance: number, since: number): number | null {
  const values = yearValues(rows, 'temp');
  const years = known(values, [1900, Infinity]).length;
  // The current normals are needed for anomalies
  if (!known(values, [since, Infinity]).length) return null;
  if (years < MIN_YEARS || !covers(values, [1991, 2020])) return null;
  return years - distance / 2;
}

export async function findReference(
  place: Source,
  locale: string,
  today = new Date(),
  /** A station which isn't an option */
  exclude: string | null = null
): Promise<ReferenceStation | null> {
  // Stations which still report: those with measurements for the last two years
  const year = today.getFullYear();
  const [recent, nearby] = await Promise.all([
    fetchSeries('annual', place, { start: year - 2, end: year - 1, parameters: ['temp'], model: false }),
    fetchNearby(place.lat, place.lon)
  ]);
  const active = new Set(recent.meta.stations?.map((station) => station.id));
  const candidates = nearby
    .filter((station) => active.has(station.id) && station.id !== exclude)
    .filter(
      ({ elevation }) =>
        elevation === null ||
        typeof place.elevation !== 'number' ||
        Math.abs(elevation - place.elevation) <= MAX_ELEVATION_DIFFERENCE
    )
    .map((station) => ({ station, distance: effectiveDistance(station, place.elevation) }))
    .sort((a, b) => a.distance - b.distance)
    .slice(0, CANDIDATES);

  const scored = await Promise.all(
    candidates.map(async ({ station, distance }) => {
      const source = { station: station.id, lat: station.latitude, lon: station.longitude };
      // A station which fails to load isn't worth failing the page for
      const series = await fetchSeries('annual', source, { parameters: ['temp'], model: false }).catch(() => null);
      return { station, score: series ? score(series.data, distance, year - 2) : null };
    })
  );
  let best: { station: Station; score: number } | null = null;
  for (const { station, score } of scored)
    if (score !== null && (!best || score > best.score)) best = { station, score };
  if (!best) return null;
  const { station } = best;
  return {
    id: station.id,
    name: stationLabel(station, locale),
    distance: station.distance ?? 0,
    elevation: station.elevation
  };
}
