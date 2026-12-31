<template>
  <div class="page-background">
    <div class="stations container page-body">
      <header class="page-header">
        <h1>{{ t('title') }}</h1>
        <p class="stations-lead">{{ t('lead') }}</p>
      </header>

      <LoadError v-if="failed" @retry="load" />
      <template v-else>
        <KpiRow v-if="stations" :items="stats" class="stations-stats" />
        <Skeleton v-else :height="58" class="stations-stats" />

        <section ref="finder" class="stations-finder" :aria-label="t('title')">
          <form class="stations-filters" role="search" @submit.prevent>
            <div class="stations-search">
              <icon :icon="['fas', 'search']" aria-hidden="true" />
              <input
                v-model="query"
                type="search"
                class="form-control"
                autocomplete="off"
                spellcheck="false"
                :placeholder="t('search')"
                :aria-label="t('search')"
              />
            </div>
            <button
              type="button"
              class="btn btn-light stations-filter-toggle"
              :class="{ active: country || years || active }"
              :aria-label="t('filters')"
              :title="t('filters')"
              :aria-expanded="filtersOpen"
              aria-controls="stations-options"
              @click="filtersOpen = !filtersOpen"
            >
              <icon :icon="['fas', 'sliders']" />
            </button>
            <div id="stations-options" class="stations-options" :class="{ open: filtersOpen }">
              <select v-model="country" class="form-select" :aria-label="t('country')">
                <option value="">{{ t('allCountries') }}</option>
                <option v-for="item in countries" :key="item.code" :value="item.code">
                  {{ item.name }} ({{ format.number(item.count, 0) }})
                </option>
              </select>
              <select v-model.number="years" class="form-select" :aria-label="t('record')">
                <option :value="0">{{ t('anyRecord') }}</option>
                <option v-for="n in RECORD_YEARS" :key="n" :value="n">{{ t('minYears', { n }) }}</option>
              </select>
              <div class="form-check form-switch stations-switch">
                <input id="stations-active" v-model="active" class="form-check-input" type="checkbox" role="switch" />
                <label class="form-check-label" for="stations-active">{{ t('activeOnly') }}</label>
              </div>
            </div>
            <div class="stations-actions">
              <button
                type="button"
                class="btn btn-light"
                :disabled="!stations || locating"
                :title="t('nearMe')"
                :aria-label="t('nearMe')"
                @click="locate"
              >
                <span v-if="locating" class="spinner-border spinner-border-sm" aria-hidden="true" />
                <icon v-else :icon="['fas', 'crosshairs']" />
                <span class="stations-near">{{ t('nearMe') }}</span>
              </button>
              <button type="button" class="btn btn-light stations-random" :disabled="!stations" @click="random">
                {{ t('random') }}
              </button>
            </div>
          </form>
          <p v-if="locationFailed" class="stations-message" role="alert">{{ t('locationFailed') }}</p>

          <div class="stations-browser">
            <div class="stations-map">
              <DirectoryMap
                ref="map"
                :stations="matches"
                :selected="selected"
                :label="t('map')"
                @select="selected = $event"
                @ready="mapReady = true"
                @move="bounds = $event"
              />
              <div v-if="!stations" class="stations-map-loading" role="status">
                <span class="spinner-border text-primary" aria-hidden="true" />
                <span class="visually-hidden">{{ t('$phrases.loading') }}</span>
              </div>
              <div v-if="selected" class="stations-selected">
                <StationItem :station="selected" />
                <div class="stations-selected-actions">
                  <router-link class="btn btn-sm btn-primary" :to="`/${locale}/station/${selected.id}`">{{
                    t('open')
                  }}</router-link>
                  <button type="button" class="btn btn-sm btn-light" @click="selected = null">{{ t('close') }}</button>
                </div>
              </div>
              <div v-else class="stations-legend">
                <span class="stations-legend-title">{{ t('legend') }}</span>
                <div>
                  <span v-for="item in [...RECORD_CLASSES].reverse()" :key="item.min">
                    <i :style="{ background: item.color }" />{{ item.min ? `${item.min}+` : '< 30' }}
                  </span>
                  <span><i class="outline" />{{ t('inactive') }}</span>
                </div>
              </div>
            </div>

            <div class="stations-list">
              <div class="stations-list-header">
                <span aria-live="polite">
                  <strong>{{
                    inView
                      ? t('inView', { n: format.number(visible.length, 0) })
                      : t('found', { n: format.number(visible.length, 0) })
                  }}</strong>
                  <button v-if="filtered" type="button" class="btn btn-link btn-sm" @click="reset">
                    {{ t('reset') }}
                  </button>
                </span>
                <select v-model="sort" class="form-select form-select-sm" :aria-label="t('sort')">
                  <option v-for="item in sorts" :key="item" :value="item">{{ t(`sorts.${item}`) }}</option>
                </select>
              </div>
              <div v-if="!stations" class="p-3">
                <Skeleton :height="420" />
              </div>
              <div v-else-if="!visible.length" class="stations-none">
                <p>{{ matches.length ? t('noneInView') : t('none') }}</p>
                <button v-if="matches.length" type="button" class="btn btn-light" @click="map?.fit(matches)">
                  {{ t('showAll') }}
                </button>
                <button v-else type="button" class="btn btn-light" @click="reset">{{ t('reset') }}</button>
              </div>
              <div v-else ref="list" class="stations-list-items">
                <StationItem
                  v-for="station in visible.slice(0, limit)"
                  :key="station.id"
                  :station="station"
                  :value="valueOf(station)"
                />
                <button
                  v-if="visible.length > limit"
                  type="button"
                  class="btn btn-link w-100 py-3"
                  @click="limit += PAGE"
                >
                  {{ t('more') }}
                </button>
              </div>
            </div>
          </div>
          <p class="stations-note">{{ t('note') }}</p>
        </section>

        <template v-if="stations">
          <div class="dash-slot">
            <Ad slot-id="3216865845" />
          </div>

          <Section id="discover" :title="t('discover.title')" :subtitle="t('discover.lead')">
            <div class="stations-discover">
              <div v-for="card in discover" :key="card.sort">
                <div class="stations-top-header">
                  <h3>{{ card.title }}</h3>
                  <span v-if="card.note">{{ card.note }}</span>
                </div>
                <StationItem
                  v-for="station in card.stations"
                  :key="station.id"
                  :station="station"
                  :value="valueOf(station, card.sort)"
                />
                <button type="button" class="btn btn-link stations-top-more" @click="showSorted(card.sort)">
                  {{ t('discover.showAll') }} <icon :icon="['fas', 'arrow-right']" />
                </button>
              </div>
            </div>
          </Section>

          <Section id="countries" :title="t('countries')">
            <template #actions>
              <input
                v-model="countryQuery"
                type="search"
                class="form-control stations-country-search"
                :placeholder="t('findCountry')"
                :aria-label="t('findCountry')"
              />
            </template>
            <div class="stations-countries">
              <button v-for="item in shownCountries" :key="item.code" type="button" @click="showCountry(item.code)">
                <img :src="flagUrl(item.code)" alt="" width="22" height="16" loading="lazy" />
                <span>{{ item.name }}</span>
                <small>{{ format.number(item.count, 0) }}</small>
              </button>
            </div>
            <button
              v-if="shownCountries.length < foundCountries.length"
              type="button"
              class="btn btn-light mt-3"
              @click="allCountries = true"
            >
              {{ t('allShown') }} ({{ foundCountries.length }})
            </button>
          </Section>
        </template>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, ref, shallowRef, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import { useRoute, useRouter } from 'vue-router';
import { useHead } from '@unhead/vue';
import LoadError from '~/components/alerts/LoadError.vue';
import Skeleton from '~/components/location/Skeleton.vue';
import Ad from '~/components/Ad.vue';
import Section from '~/components/dashboard/Section.vue';
import KpiRow from '~/components/location/KpiRow.vue';
import { COLORS } from '~/components/location/chart';
import { useFormat } from '~/components/location/format';
import DirectoryMap from '~/components/stations/DirectoryMap.vue';
import StationItem from '~/components/stations/StationItem.vue';
import messages from '~/components/stations/stations.i18n.json';
import { loadDirectory } from '~/components/stations/loadDirectory';
import {
  RECORD_CLASSES,
  countStations,
  distanceKm,
  filterStations,
  fold,
  inBounds,
  sortStations,
  type Bounds,
  type Sort,
  type StationRecord
} from '~/components/stations/directory';
import { countryName } from '~/utils/countries';
import { flagUrl } from '~/utils/flags';
import { usePhone } from '~/utils/phone';
import { stationsDescription, stationsTitle } from '~/seo/meta';

const RECORD_YEARS = [30, 60, 100, 150];
/** Stations added to the list at a time */
const PAGE = 50;
/** Countries shown before the list is expanded */
const TOP_COUNTRIES = 40;

const { t, locale } = useI18n({ messages });
const format = useFormat();
const route = useRoute();
const router = useRouter();

useHead({
  title: computed(() => stationsTitle(locale.value)),
  meta: computed(() => [{ name: 'description', content: stationsDescription(locale.value) }])
});

/* Data ------------------------------------------------------------------------- */

const stations = shallowRef<StationRecord[] | null>(null);
const failed = ref(false);
async function load() {
  failed.value = false;
  try {
    stations.value = await loadDirectory(locale.value);
  } catch {
    failed.value = true;
    // The map is gone, a new one starts with the whole world
    bounds.value = null;
    mapReady.value = false;
    return;
  }
  // Unknown country in the link
  if (country.value && !countries.value.some(({ code }) => code === country.value)) country.value = '';
  await nextTick();
  if (country.value || query.value) fitWhenReady();
}

/* Filters (kept in the URL) ---------------------------------------------------- */

const text = (value: unknown) => (typeof value === 'string' ? value : '');
const query = ref(text(route.query.q));
const country = ref(text(route.query.country).toUpperCase());
const years = ref(RECORD_YEARS.find((n) => String(n) === route.query.years) ?? 0);
const active = ref(route.query.active === '1');
/** Small screens: the filters are only shown on demand */
const filtersOpen = ref(false);
const phone = usePhone();
const position = shallowRef<{ lat: number; lon: number } | null>(null);
const sorts = computed<Sort[]>(() => [
  ...(position.value ? (['distance'] as const) : []),
  'years',
  'name',
  'elevation',
  'north',
  'south'
]);
const sort = ref<Sort>(sorts.value.find((s) => s === route.query.sort) ?? 'years');

const filtered = computed(() => Boolean(query.value.trim() || country.value || years.value || active.value));
const matches = computed(() =>
  filterStations(stations.value ?? [], {
    query: query.value,
    country: country.value || null,
    years: years.value,
    active: active.value,
    bounds: null
  })
);

/** Area the visitor has moved the map to: the list is limited to it */
const mapReady = ref(false);
const bounds = shallowRef<Bounds | null>(null);
const sorted = computed(() => sortStations(matches.value, sort.value, locale.value, position.value));
const visible = computed(() => (bounds.value ? sorted.value.filter((s) => inBounds(s, bounds.value!)) : sorted.value));
const inView = computed(() => bounds.value !== null);

const list = ref<HTMLElement>();
const limit = ref(PAGE);
watch(visible, () => {
  limit.value = PAGE;
  list.value?.scrollTo({ top: 0 });
});

/** Query of the filters, as it was last written to the URL */
let own = '';
const queryKey = (value: Record<string, unknown>) =>
  ['q', 'country', 'years', 'active', 'sort'].map((key) => text(value[key])).join('|');
watch([query, country, years, active, sort], () => {
  const next = {
    q: query.value.trim() || undefined,
    country: country.value || undefined,
    years: years.value ? String(years.value) : undefined,
    active: active.value ? '1' : undefined,
    // The visitor's position isn't in the URL
    sort: sort.value === 'years' || sort.value === 'distance' ? undefined : sort.value
  };
  own = queryKey(next);
  router.replace({ query: next });
});
// The page is opened again while it's shown (navigation, back, forward): take over its (missing) filters
watch(
  () => route.query,
  (next) => {
    if (route.name !== 'Stations' || queryKey(next) === own) return;
    query.value = text(next.q);
    country.value = text(next.country).toUpperCase();
    years.value = RECORD_YEARS.find((n) => String(n) === next.years) ?? 0;
    active.value = next.active === '1';
    sort.value = sorts.value.find((s) => s === next.sort) ?? 'years';
    if (!filtered.value) map.value?.world();
  }
);

/* Map -------------------------------------------------------------------------- */

const map = ref<InstanceType<typeof DirectoryMap>>();
const finder = ref<HTMLElement>();
const selected = shallowRef<StationRecord | null>(null);
watch(matches, (found) => {
  if (selected.value && !found.includes(selected.value)) selected.value = null;
});

/** The map may still be loading: it reports its bounds once it's ready */
function fitWhenReady() {
  if (mapReady.value) map.value?.fit(matches.value);
  else watch(mapReady, () => map.value?.fit(matches.value), { once: true });
}
watch(country, async (code) => {
  if (!stations.value) return;
  await nextTick();
  if (code) map.value?.fit(matches.value);
  else map.value?.world();
});
let searching: ReturnType<typeof setTimeout> | undefined;
watch(query, () => {
  clearTimeout(searching);
  // Show what was found, once the visitor stops typing
  searching = setTimeout(() => {
    if (query.value.trim() && matches.value.length) map.value?.fit(matches.value);
  }, 400);
});

const scrollToFinder = () => finder.value?.scrollIntoView({ block: 'start' });
function reset() {
  query.value = '';
  country.value = '';
  years.value = 0;
  active.value = false;
  map.value?.world();
}
async function showCountry(code: string) {
  reset();
  country.value = code;
  scrollToFinder();
  // Also if it was selected before
  await nextTick();
  map.value?.fit(matches.value);
}
function showSorted(by: Sort) {
  reset();
  active.value = true;
  sort.value = by;
  scrollToFinder();
}
function random() {
  // Rather one with something to see
  const choice = matches.value.filter((s) => s.active && s.years >= 30);
  const from = choice.length ? choice : matches.value;
  if (!from.length) return;
  selected.value = from[Math.floor(Math.random() * from.length)];
  map.value?.show(selected.value);
}

const locating = ref(false);
const locationFailed = ref(false);
function locate() {
  locationFailed.value = false;
  if (!navigator.geolocation) {
    locationFailed.value = true;
    return;
  }
  locating.value = true;
  navigator.geolocation.getCurrentPosition(
    ({ coords }) => {
      locating.value = false;
      position.value = { lat: coords.latitude, lon: coords.longitude };
      sort.value = 'distance';
      const nearest = sortStations(matches.value, 'distance', locale.value, position.value).slice(0, 12);
      map.value?.fit(nearest);
    },
    () => {
      locating.value = false;
      locationFailed.value = true;
    },
    { timeout: 15_000, maximumAge: 600_000 }
  );
}

/* Figures and lists ------------------------------------------------------------ */

const count = (list: StationRecord[]) => format.number(list.length, 0);
const stats = computed(() => {
  const all = stations.value ?? [];
  return [
    { label: t('stats.stations'), value: count(all), icon: { name: 'tower-broadcast', color: COLORS.cold } },
    {
      label: t('stats.active'),
      value: count(all.filter((s) => s.active)),
      icon: { name: 'signal', color: COLORS.pres }
    },
    {
      label: t('stats.countries'),
      value: format.number(countries.value.length, 0),
      icon: { name: 'globe', color: COLORS.tmin }
    },
    {
      label: t('stats.century'),
      value: count(all.filter((s) => s.years >= 100)),
      icon: { name: 'clock-rotate-left', color: COLORS.tsun }
    }
  ];
});

/** What the list is sorted by (undefined: length of the record) */
function valueOf(station: StationRecord, by: Sort = sort.value): string | undefined {
  if (by === 'elevation') return station.elevation === null ? '–' : format.height(station.elevation);
  if (by === 'north' || by === 'south')
    return `${format.number(Math.abs(station.lat), 1)}° ${station.lat < 0 ? 'S' : 'N'}`;
  if (by === 'distance' && position.value) return format.distance(distanceKm(station, position.value));
  return undefined;
}

const discover = computed(() => {
  const working = (stations.value ?? []).filter((s) => s.active);
  const top = (by: Sort) => sortStations(working, by, locale.value);
  const seen = new Set<string>();
  const longest = top('years').filter((s) => !seen.has(s.country) && seen.add(s.country));
  return [
    {
      sort: 'years' as Sort,
      title: t('discover.longest'),
      note: t('discover.longestNote'),
      stations: longest.slice(0, 5)
    },
    ...(['elevation', 'north', 'south'] as const).map((by) => ({
      sort: by as Sort,
      title: t(`sorts.${by}`),
      note: '',
      stations: top(by).slice(0, 5)
    }))
  ];
});

const countries = computed(() =>
  countStations(stations.value ?? [], (code) => countryName(code, locale.value), locale.value)
);
const countryQuery = ref('');
const allCountries = ref(false);
const foundCountries = computed(() => {
  const words = fold(countryQuery.value).trim();
  return countries.value.filter(({ name, code }) => fold(name).includes(words) || code.toLowerCase() === words);
});
const shownCountries = computed(() => {
  const most = phone.value ? 10 : TOP_COUNTRIES;
  if (allCountries.value || countryQuery.value.trim() || foundCountries.value.length <= most)
    return foundCountries.value;
  // The countries with the most stations, in alphabetical order
  const top = new Set([...foundCountries.value].sort((a, b) => b.count - a.count).slice(0, most));
  return foundCountries.value.filter((item) => top.has(item));
});

onMounted(load);
</script>

<style lang="scss" scoped>
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

.stations-lead {
  max-width: 56rem;
  margin: 0.4rem 0 0;
  color: var(--ms-muted);

  @include media-breakpoint-down(sm) {
    display: none;
  }
}

.stations-stats {
  margin: 1.75rem 0 2.25rem;

  @include media-breakpoint-down(sm) {
    margin: 1rem 0 1.25rem;
  }
}

.stations-finder {
  // Below the sticky navbar
  scroll-margin-top: 80px;
}

.stations-filters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.6rem;
  margin-bottom: 0.75rem;

  .form-select {
    flex: 1 1 150px;
    width: auto;
    max-width: 100%;

    @include media-breakpoint-up(lg) {
      max-width: 210px;
    }
  }
}

.stations-search {
  position: relative;
  flex: 1 1 240px;

  @include media-breakpoint-down(lg) {
    flex: 1 1 0;
  }

  svg {
    position: absolute;
    top: 50%;
    left: 0.85rem;
    transform: translateY(-50%);
    color: var(--ms-subtle);
    font-size: 0.85rem;
    pointer-events: none;
  }

  .form-control {
    padding-left: 2.3rem;
  }
}

.stations-switch {
  margin: 0 0.35rem;
  font-size: 0.9rem;
  white-space: nowrap;
}

.stations-near {
  margin-left: 0.5rem;
}

// Below `lg` everything is in one line: search, filters and location; the filters open below
.stations-filter-toggle {
  display: none;
}

.stations-options {
  display: contents;
}

@include media-breakpoint-down(lg) {
  .stations-filter-toggle {
    position: relative;
    display: block;
    order: 1;

    // Some filters are set
    &.active::after {
      content: '';
      position: absolute;
      top: 5px;
      right: 5px;
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--ms-primary);
    }
  }

  .stations-options {
    display: none;
    flex: 0 0 100%;
    flex-wrap: wrap;
    order: 2;
    gap: 0.6rem;
    align-items: center;

    &.open {
      display: flex;
    }
  }

  .stations-near,
  .stations-random {
    display: none;
  }
}

.stations-actions {
  display: flex;
  gap: 0.6rem;

  .btn {
    white-space: nowrap;
  }
}

.stations-message {
  color: var(--bs-danger);
  font-size: 0.875rem;
}

.stations-browser {
  display: grid;
  grid-template-columns: minmax(0, 1fr);

  @include media-breakpoint-up(lg) {
    grid-template-columns: minmax(0, 1fr) 350px;
    column-gap: 2rem;
    height: clamp(460px, 72vh, 680px);
  }
}

.stations-map {
  position: relative;
  overflow: hidden;
  height: 45vh;
  min-height: 300px;
  border-radius: var(--ms-radius-lg);

  @include media-breakpoint-up(lg) {
    height: auto;
    min-height: 0;
  }
}

.stations-map-loading {
  position: absolute;
  z-index: 500;
  inset: 0;
  display: grid;
  place-items: center;
  background: rgba(255, 255, 255, 0.6);
}

.stations-selected,
.stations-legend {
  position: absolute;
  z-index: 500;
  bottom: 1.6rem;
  left: 0.75rem;
  max-width: calc(100% - 1.5rem);
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.95);
  box-shadow: var(--ms-shadow);
}

.stations-selected {
  width: 330px;
  overflow: hidden;
}

.stations-selected-actions {
  display: flex;
  gap: 0.5rem;
  padding: 0.35rem 1rem 0.8rem;
}

.stations-legend {
  padding: 0.45rem 0.75rem;
  color: var(--ms-text);
  font-size: 0.75rem;

  > div {
    display: flex;
    flex-wrap: wrap;
    gap: 0.15rem 0.8rem;
  }

  i {
    display: inline-block;
    width: 10px;
    height: 10px;
    margin-right: 0.35rem;
    border-radius: 50%;

    &.outline {
      border: 2.5px solid #4fa9dc;
      background: #fff;
    }
  }
}

.stations-legend-title {
  display: block;
  font-weight: 600;
}

.stations-list {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.stations-list-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.7rem 0;
  border-bottom: 1px solid var(--ms-border);

  @include media-breakpoint-up(lg) {
    padding-top: 0;
  }

  font-size: 0.875rem;

  .form-select {
    flex-shrink: 0;
    width: auto;
    max-width: 170px;
  }

  .btn-link {
    display: block;
    padding: 0;
    font-size: 0.78rem;
  }
}

.stations-list-items {
  flex: 1;
  overflow-y: auto;
  min-height: 0;

  // On small screens the page scrolls past the list, not only inside of it
  @include media-breakpoint-down(lg) {
    max-height: 45vh;
  }

  > :not(:last-child) {
    border-bottom: 1px solid var(--ms-surface-2);
  }

  // Lines up with the header; room for the scrollbar
  :deep(.station-item) {
    padding-right: 0.75rem;
    padding-left: 0;
  }
}

.stations-none {
  padding: 3rem 1.5rem;
  color: var(--ms-muted);
  text-align: center;
}

.stations-note {
  margin: 0.6rem 0 0;
  color: var(--ms-muted);
  font-size: 0.8rem;
}

.stations-discover {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr));
  gap: 2rem 3rem;

  // Two by two rather than three and one
  @include media-breakpoint-up(lg) {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  // Phones: only the first three of each
  @include media-breakpoint-down(sm) {
    gap: 1.5rem;

    :deep(.station-item:nth-of-type(n + 4)) {
      display: none;
    }
  }

  // Lines up with the titles, the hover background reaches a bit further
  :deep(.station-item) {
    margin: 0 -0.6rem;
    padding: 0.55rem 0.6rem;
    border-radius: 8px;
  }
}

.stations-top-header {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 0.4rem;

  h3 {
    margin: 0;
    color: var(--ms-ink);
    font-size: 1rem;
    font-weight: 600;
  }

  span {
    color: var(--ms-muted);
    font-size: 0.8rem;
  }
}

.stations-top-more {
  padding: 0.4rem 0;
  font-size: 0.85rem;
  font-weight: 600;
  text-decoration: none;

  svg {
    margin-left: 0.15rem;
    font-size: 0.7rem;
  }
}

.stations-country-search {
  width: 220px;

  @include media-breakpoint-down(sm) {
    width: 150px;
  }
}

.stations-countries {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 230px), 1fr));
  gap: 0 3rem;

  button {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    min-width: 0;
    padding: 0.55rem 0;
    border: 0;
    border-bottom: 1px solid var(--ms-surface-2);
    background: none;
    color: var(--ms-ink);
    font-size: 0.875rem;
    text-align: left;

    &:hover,
    &:focus-visible {
      outline: 0;
      border-color: var(--ms-primary);
      color: var(--ms-primary);
    }

    span {
      flex: 1;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    small {
      color: var(--ms-muted);
      font-variant-numeric: tabular-nums;
    }

    img {
      border-radius: 2px;
      box-shadow: 0 0 0 1px rgba(15, 27, 45, 0.08);
    }
  }
}
</style>
