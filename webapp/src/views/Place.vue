<template>
  <template v-if="place">
    <LocationPage
      :id="place.id"
      type="place"
      :name="place.name"
      :country="place.country"
      :region="place.region"
      :latitude="place.location.latitude"
      :longitude="place.location.longitude"
      :elevation="place.location.elevation"
      :timezone="place.timezone"
      :station="station"
    >
      <!-- Be transparent about interpolated data -->
      <template #notice="{ sources }">
        <InterpolationNotice v-if="!station" :place="place.name" :sources="sources" />
      </template>
      <template #about>
        <About
          :country="place.country"
          :region="place.region"
          :latitude="place.location.latitude"
          :longitude="place.location.longitude"
          :elevation="place.location.elevation"
          :timezone="place.timezone"
        >
          <!-- Attribution of the place data, link to correct it at the source -->
          <SourceNote
            v-if="place.source"
            source="GeoNames"
            source-url="https://www.geonames.org"
            :edit-url="place!.source!.url"
            :modified="place!.source!.modified"
          />
        </About>
      </template>
    </LocationPage>
    <!-- Source of the data: the place itself or a nearby station -->
    <Teleport v-if="tabOf(route.params.tab) !== 'about'" defer to="#location-bar-actions">
      <StationSelector
        class="location-bar-station"
        :place="place!.name"
        :stations="nearby"
        :selected="station"
        align-end
        @change="changeStation"
      />
    </Teleport>
  </template>
  <NotFound v-else-if="notFound" />
  <div v-else-if="error" class="container my-5">
    <LoadError :error="error" @retry="load" />
  </div>
</template>

<script setup lang="ts">
import { computed, defineAsyncComponent, getCurrentInstance, ref } from 'vue';
import { useI18n } from 'vue-i18n';
import { useRoute, useRouter } from 'vue-router';
import { useHead } from '@unhead/vue';
import LocationPage from '~/components/location/LocationPage.vue';
import InterpolationNotice from '~/components/location/InterpolationNotice.vue';
import SourceNote from '~/components/panels/SourceNote.vue';
import NotFound from '~/views/NotFound.vue';
import LoadError from '~/components/alerts/LoadError.vue';
import StationSelector from '~/components/StationSelector.vue';
import { ApiError, fetchJson } from '~/utils/api';
import { API, fetchNearby, isStationId, stationLabel } from '~/utils/meteostat';
import { tabOf } from '~/seo/tabs';

const About = defineAsyncComponent(() => import('~/components/location/About.vue'));

interface Place {
  id: string;
  name: string;
  country: string;
  region: string | null;
  location: { latitude: number; longitude: number; elevation: number | null };
  timezone: string | null;
  source: { url: string; modified?: string } | null;
}

const { locale } = useI18n();
const route = useRoute();
const router = useRouter();
const { $loading, $loaded } = getCurrentInstance()!.appContext.config.globalProperties;

const place = ref<Place | null>(null);
/** The API does not know this place */
const notFound = ref(false);
const error = ref<unknown>(null);
/** Number of stations to choose from */
const NEARBY = 7;
/** Nearby weather stations */
const nearby = ref<Array<{ id: string; name: string; distance: number }>>([]);
/** Selected weather station (?s=); null: interpolated data for the place */
const station = computed(() => (isStationId(route.query.s) ? route.query.s : null));

useHead({
  meta: computed(() => (notFound.value ? [{ name: 'robots', content: 'noindex' }] : []))
});

async function load() {
  error.value = null;
  $loading('meta');
  try {
    const { data } = await fetchJson(`${API}/app/places/${route.params.id}?lang=${locale.value}`);
    if (data?.id) {
      place.value = data;
      loadNearby(data);
    } else notFound.value = true;
  } catch (e) {
    // Unknown place: 404 page; offline, timeout or server error: retry
    if (e instanceof ApiError && e.status === 404) notFound.value = true;
    else error.value = e;
  } finally {
    $loaded('meta');
  }
}

/** Without them there are still the interpolated data */
async function loadNearby({ location }: Place) {
  try {
    const stations = await fetchNearby(location.latitude, location.longitude);
    nearby.value = stations.slice(0, NEARBY).map((other) => ({
      id: other.id,
      name: stationLabel(other, locale.value),
      distance: other.distance ?? 0
    }));
  } catch {
    nearby.value = [];
  }
}

/** Switch the source of the data; kept in the URL (?s=) */
function changeStation(id: string | null) {
  if (id !== station.value) router.push({ query: { ...route.query, s: id ?? undefined } });
}

load();
</script>
