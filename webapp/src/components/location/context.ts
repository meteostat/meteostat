import { computed, inject, onScopeDispose, ref, watch, type ComputedRef, type InjectionKey, type Ref } from 'vue';
import { NORMAL_PERIODS, normalPeriods, type Period } from '~/utils/climate';
import { fetchSeries, type Series, type SeriesOptions, type Source } from '~/utils/meteostat';
import { findReference, type ReferenceStation } from '~/utils/reference';
import type { LocationTab } from '~/seo/tabs';

/** What the tabs of a station or place page know about their location (provided by LocationPage) */
export interface LocationContext {
  type: 'station' | 'place';
  id: string;
  name: ComputedRef<string>;
  latitude: number;
  timezone: string | null;
  /** The data shown: the station, or the place itself (interpolated) or its selected station */
  source: ComputedRef<Source>;
  /**
   * The data for comparisons over time (src/utils/reference.ts): the same station, or a place's
   * reference station. Null while it's determined.
   */
  comparison: ComputedRef<Source | null>;
  /** The reference station of a place, if its own data isn't used for comparisons */
  reference: Ref<ReferenceStation | null>;
  /** Link to another tab */
  tabLink: (tab: LocationTab, query?: Record<string, string>) => { path: string; query: Record<string, any> };
}

export const LOCATION: InjectionKey<LocationContext> = Symbol('location');

export function useLocation(): LocationContext {
  const location = inject(LOCATION);
  if (!location) throw new Error('Only available within LocationPage');
  return location;
}

/**
 * Options for climate data and comparisons over time. For stations they rest on measurements only:
 * model data would continue the record of a station that closed decades ago.
 */
export const climateOptions = (
  source: Source,
  settings: { imperial: boolean; model: boolean }
): Pick<SeriesOptions, 'imperial' | 'model'> => ({
  imperial: settings.imperial,
  model: source.station ? false : settings.model
});

export interface AsyncData<T> {
  data: Ref<T | null>;
  loading: ComputedRef<boolean>;
  error: Ref<boolean>;
  retry: () => void;
}

/**
 * Load data and reload it when its dependencies change. `load` returns null as long as something
 * it depends on isn't known. Results of outdated requests are ignored; with the signal, they don't
 * keep the API busy either.
 */
export function useAsync<T>(load: (signal: AbortSignal) => Promise<T> | null): AsyncData<T> {
  const data = ref(null) as Ref<T | null>;
  const error = ref(false);
  const attempt = ref(0);
  let current = 0;
  let controller: AbortController | null = null;
  const start = () => {
    const outdated = controller;
    controller = new AbortController();
    const promise = load(controller.signal);
    // Afterwards, in case both need the same response
    outdated?.abort();
    return promise;
  };

  watch(
    () => [attempt.value, start()] as const,
    async ([, promise]) => {
      const request = ++current;
      error.value = false;
      data.value = null;
      if (!promise) return;
      try {
        const result = await promise;
        if (request === current) data.value = result;
      } catch {
        if (request === current) error.value = true;
      }
    },
    { immediate: true }
  );
  onScopeDispose(() => {
    current++;
    controller?.abort();
  });

  return { data, error, loading: computed(() => data.value === null && !error.value), retry: () => attempt.value++ };
}

/** For stations with a short record, once `needed`: a nearby station with a long one */
export function useAlternative(needed: () => boolean, locale: string): Ref<ReferenceStation | null> {
  const { type, source } = useLocation();
  const alternative = ref<ReferenceStation | null>(null);
  watch(
    needed,
    async (value) => {
      if (type !== 'station' || !value || alternative.value) return;
      alternative.value = await findReference(
        { ...source.value, station: null },
        locale,
        new Date(),
        source.value.station
      ).catch(() => null);
    },
    { immediate: true }
  );
  return alternative;
}

/** Climate normals of the latest period with enough data: closed stations have none for the current one */
export async function fetchLatestNormals(
  source: Source,
  options: Pick<SeriesOptions, 'imperial' | 'model'>
): Promise<Series> {
  const load = ([start, end]: Period) => fetchSeries('normals', source, { ...options, start, end });
  const hasData = ({ data }: Series) => data.some((row) => row.temp != null || row.prcp != null);
  const current = await load(NORMAL_PERIODS[0]);
  if (hasData(current)) return current;
  const annual = await fetchSeries('annual', source, { ...options, parameters: ['temp', 'prcp'] });
  for (const period of normalPeriods(annual.data)) {
    if (period === NORMAL_PERIODS[0]) continue;
    const normals = await load(period);
    if (hasData(normals)) return normals;
  }
  return current;
}
