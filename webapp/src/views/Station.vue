<template>
  <LocationPage
    v-if="station"
    :id="station.id"
    type="station"
    :name="name"
    :country="station.country"
    :latitude="station.latitude"
    :longitude="station.longitude"
    :elevation="station.elevation"
    :timezone="station.timezone"
    :station="station.id"
  >
    <template #about>
      <About
        :country="station.country"
        :region="station.region"
        :latitude="station.latitude"
        :longitude="station.longitude"
        :elevation="station.elevation"
        :timezone="station.timezone"
        :station="station"
        @vue:mounted="loadModified(station.id)"
      >
        <!-- Source of the station meta data, link to correct it -->
        <SourceNote
          source="GitHub"
          :source-url="`${STATIONS_REPO}/commits/main/stations/${station.id}.json`"
          :edit-url="`${STATIONS_REPO}/edit/main/stations/${station.id}.json`"
          :modified="modified"
        />
      </About>
    </template>
  </LocationPage>
  <NotFound v-else-if="notFound" />
  <div v-else-if="error" class="container my-5">
    <LoadError :error="error" @retry="load" />
  </div>
</template>

<script setup lang="ts">
import { computed, defineAsyncComponent, getCurrentInstance, ref } from 'vue';
import { useI18n } from 'vue-i18n';
import { useRoute } from 'vue-router';
import { useHead } from '@unhead/vue';
import LocationPage from '~/components/location/LocationPage.vue';
import SourceNote from '~/components/panels/SourceNote.vue';
import NotFound from '~/views/NotFound.vue';
import LoadError from '~/components/alerts/LoadError.vue';
import { ApiError } from '~/utils/api';
import { fetchStation, stationLabel, type Station } from '~/utils/meteostat';

const About = defineAsyncComponent(() => import('~/components/location/About.vue'));

/** Station meta data: one JSON file per station */
const STATIONS_REPO = 'https://github.com/meteostat/weather-stations';

const { locale } = useI18n();
const route = useRoute();
const { $loading, $loaded } = getCurrentInstance()!.appContext.config.globalProperties;

const station = ref<Station | null>(null);
const name = computed(() => (station.value ? stationLabel(station.value, locale.value) : ''));
/** The API does not know this station */
const notFound = ref(false);
const error = ref<unknown>(null);
/** Date of the last commit to the station's file (null if unknown) */
const modified = ref<string | undefined>();

useHead({
  meta: computed(() => (notFound.value ? [{ name: 'robots', content: 'noindex' }] : []))
});

async function load() {
  error.value = null;
  $loading('meta');
  try {
    station.value = await fetchStation(String(route.params.id));
  } catch (e) {
    // Unknown station: 404 page; offline, timeout or server error: retry
    if (e instanceof ApiError && e.status === 404) notFound.value = true;
    else error.value = e;
  } finally {
    $loaded('meta');
  }
}

/**
 * Last change of the station's file in the weather-stations repository, for the "About" tab.
 * Anonymous GitHub API requests are limited (60 per hour and IP): on any error, the date is left out.
 */
async function loadModified(id: string) {
  if (modified.value) return;
  try {
    const url = `https://api.github.com/repos/meteostat/weather-stations/commits?path=stations/${encodeURIComponent(id)}.json&per_page=1`;
    const response = await fetch(url, { signal: AbortSignal.timeout(5000) });
    if (response.ok) modified.value = (await response.json())?.[0]?.commit?.committer?.date;
  } catch {
    // No date
  }
}

load();
</script>
