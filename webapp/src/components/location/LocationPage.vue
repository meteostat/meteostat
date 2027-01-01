<template>
  <LocationNavbar :name="name" :country="country" :tabs="tabs" />
  <div class="page-background">
    <div class="container page-body">
      <header class="page-header">
        <p class="location-eyebrow">
          <img :src="flagUrl(country)" alt="" width="20" height="15" />
          <span>{{ [t(type === 'station' ? 'weatherStation' : 'place'), ...details].join(' · ') }}</span>
        </p>
        <h1>{{ name }}</h1>
      </header>
      <!-- What there is to know about the station or place itself, from its page -->
      <slot v-if="tab === 'about'" name="about" />
      <!-- One tab at a time; their data stays cached (src/utils/meteostat.ts) -->
      <component :is="components[tab]" v-else :key="`${tab}-${station}`">
        <template #notice="props">
          <slot name="notice" v-bind="props" />
        </template>
      </component>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, defineAsyncComponent, provide, ref, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import { useRoute } from 'vue-router';
import { useHead } from '@unhead/vue';
import { useFormat } from './format';
import { countryName } from '~/utils/countries';
import { flagUrl } from '~/utils/flags';
import type { Source } from '~/utils/meteostat';
import { locationDescription, locationTitle, localizedUrl } from '~/seo/meta';
import { LOCATION_TABS, tabOf, tabPath, type LocationTab } from '~/seo/tabs';
import { localePath } from '~/i18n/path';
import LocationNavbar from '~/components/LocationNavbar.vue';
import { locationQuery } from '~/components/maps/view';
import { findReference, LOCATION, type ReferenceStation } from './context';

/** Page of a weather station or place: header and tabs */
const props = defineProps<{
  type: 'station' | 'place';
  id: string;
  name: string;
  country: string;
  region?: string | null;
  latitude: number;
  longitude: number;
  elevation: number | null;
  timezone: string | null;
  /** The weather station whose data is shown; null: interpolated data for the place */
  station: string | null;
}>();

const components: Record<Exclude<LocationTab, 'about'>, ReturnType<typeof defineAsyncComponent>> = {
  overview: defineAsyncComponent(() => import('./Overview.vue')),
  history: defineAsyncComponent(() => import('./History.vue')),
  climate: defineAsyncComponent(() => import('./Climate.vue')),
  'climate-change': defineAsyncComponent(() => import('./ClimateChange.vue'))
};

const { t, locale } = useI18n();
const format = useFormat();
const route = useRoute();
const tab = computed(() => tabOf(route.params.tab));

const basePath = `/${props.type}/${props.id}`;
/** Places: the selected station is kept, other parameters belong to a single tab */
const tabLink = (target: LocationTab, query: Record<string, string> = {}) => ({
  path: localePath(basePath + tabPath(target)),
  query: { ...(props.type === 'place' && props.station ? { s: props.station } : {}), ...query }
});
const tabs = computed(() => [
  ...LOCATION_TABS.map((key) => ({ key, title: t(`tabs.${key}`), to: tabLink(key), active: key === tab.value })),
  // Not a tab: the weather maps, centered on the location
  {
    key: 'maps',
    title: t('tabs.maps'),
    to: { path: localePath('/maps'), query: locationQuery(props.latitude, props.longitude, 8) },
    active: false,
    aside: true
  }
]);

const details = computed(() => {
  const country = countryName(props.country, locale.value);
  const parts = props.region ? [`${props.region}, ${country}`] : [country];
  if (props.elevation !== null) parts.push(format.height(props.elevation));
  return parts;
});

const source = computed<Source>(() => ({
  station: props.station,
  lat: props.latitude,
  lon: props.longitude,
  elevation: props.elevation
}));

/* The reference station of a place is looked up once a tab needs it (undefined: not yet) */
const reference = ref<ReferenceStation | null>(null);
const resolved = ref(false);
const comparisonError = ref<unknown>(null);
let lookup: Promise<void> | null = null;
function resolveReference() {
  lookup ??= findReference({ ...source.value, station: null }, locale.value)
    .then((station) => {
      // Without a reference station, the place's own data is used
      reference.value = station;
      resolved.value = true;
    })
    .catch((error) => {
      comparisonError.value = error;
    });
}
function retryComparison() {
  lookup = null;
  comparisonError.value = null;
  resolveReference();
}
const interpolated = computed(() => props.type === 'place' && !props.station);
watch(
  [interpolated, tab],
  () => {
    if (interpolated.value && !['history', 'about'].includes(tab.value)) resolveReference();
  },
  { immediate: true }
);

const comparison = computed<Source | null>(() => {
  if (!interpolated.value) return source.value;
  if (!resolved.value) return null;
  return reference.value ? { ...source.value, station: reference.value.id } : source.value;
});

provide(LOCATION, {
  type: props.type,
  id: props.id,
  name: computed(() => props.name),
  timezone: props.timezone,
  source,
  comparison,
  comparisonError,
  retryComparison,
  reference: computed(() => (interpolated.value ? reference.value : null)),
  tabLink
});

useHead({
  title: computed(() => locationTitle(tab.value, props.type, props.name, locale.value)),
  meta: computed(() => [
    {
      name: 'description',
      content: locationDescription(tab.value, props.type, props.name, props.country, locale.value)
    }
  ]),
  link: computed(() => [{ rel: 'canonical', href: localizedUrl(locale.value, basePath + tabPath(tab.value)) }])
});
</script>

<style lang="scss" scoped>
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

.location-eyebrow {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  margin: 0 0 0.35rem;
  color: var(--ms-muted);
  font-size: 0.875rem;
  font-weight: 500;

  img {
    flex-shrink: 0;
    border-radius: 2px;
    box-shadow: 0 0 0 1px rgb(0 0 0 / 8%);
    object-fit: cover;
  }
}
</style>

<i18n src="./location.i18n.json" />
