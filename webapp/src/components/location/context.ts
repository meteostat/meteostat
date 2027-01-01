import { computed, inject, onScopeDispose, ref, watch, type ComputedRef, type InjectionKey, type Ref } from 'vue';
import { fetchReference, stationLabel, type SeriesOptions, type Source } from '~/utils/meteostat';
import type { LocationTab } from '~/seo/tabs';

/**
 * A nearby station for comparisons over time. Which stations a place's data is interpolated from
 * changes over the decades, and these changes look like warming or cooling. The Meteostat API
 * chooses a single station with a long record instead.
 */
export interface ReferenceStation {
  id: string;
  name: string;
  /** Distance in meters */
  distance: number;
}

export async function findReference(source: Source, locale: string): Promise<ReferenceStation | null> {
  const station = await fetchReference(source);
  return station && { id: station.id, name: stationLabel(station, locale), distance: station.distance ?? 0 };
}

/** What the tabs of a station or place page know about their location (provided by LocationPage) */
export interface LocationContext {
  type: 'station' | 'place';
  id: string;
  name: ComputedRef<string>;
  timezone: string | null;
  /** The data shown: the station, or the place itself (interpolated) or its selected station */
  source: ComputedRef<Source>;
  /**
   * The data for comparisons over time: the same station, or a place's reference station. Null while it's determined.
   */
  comparison: ComputedRef<Source | null>;
  /** Why it couldn't be determined */
  comparisonError: Ref<unknown>;
  retryComparison: () => void;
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
  /** What went wrong, null if nothing did */
  error: Ref<unknown>;
  retry: () => void;
}

/**
 * Load data and reload it when its dependencies change. `load` returns null as long as something
 * it depends on isn't known. Results of outdated requests are ignored; with the signal, they don't
 * keep the API busy either.
 */
export function useAsync<T>(load: (signal: AbortSignal) => Promise<T> | null): AsyncData<T> {
  const data = ref(null) as Ref<T | null>;
  const error = ref<unknown>(null);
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
      error.value = null;
      data.value = null;
      if (!promise) return;
      try {
        const result = await promise;
        if (request === current) data.value = result;
      } catch (e) {
        if (request === current) error.value = e ?? new Error('Loading failed');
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

/** Load the data for comparisons over time, which for places need their reference station first */
export function useComparison<T>(load: (from: Source) => Promise<T>): AsyncData<T> {
  const { comparison, comparisonError, retryComparison } = useLocation();
  const result = useAsync(() => {
    if (comparisonError.value) return Promise.reject(comparisonError.value);
    return comparison.value && load(comparison.value);
  });
  return { ...result, retry: () => (comparisonError.value ? retryComparison() : result.retry()) };
}

/** For stations with a short record, once `needed`: a nearby station with a long one */
export function useAlternative(needed: () => boolean, locale: string): Ref<ReferenceStation | null> {
  const { type, source } = useLocation();
  const alternative = ref<ReferenceStation | null>(null);
  watch(
    needed,
    async (value) => {
      if (type !== 'station' || !value || alternative.value) return;
      alternative.value = await findReference(source.value, locale).catch(() => null);
    },
    { immediate: true }
  );
  return alternative;
}
