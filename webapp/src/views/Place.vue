<template>
  <div v-if="meta?.id">
    <!-- Navbar -->
    <Navbar :id="meta.id" ref="subnav" type="place" :name="meta.name" :country="meta.country" />
    <!-- Content -->
    <div class="container my-4">
      <div class="row gy-4">
        <div class="col-12 col-lg-8">
          <!-- Dashboard: interpolated point data for the place, or a nearby station's data (?s=) -->
          <Dashboard
            :key="station ?? 'point'"
            :name="meta.name"
            :station="station"
            :lat="meta.location.latitude"
            :lon="meta.location.longitude"
            :alt="meta.location.elevation"
            :tz="meta.timezone"
            @loaded="updateNavbarItems()"
          >
            <!-- Phones: the sub-navbar is full, so the picker stays in the toolbar -->
            <template v-slot:toolbarButtons>
              <StationSelector
                class="d-md-none"
                :place="meta.name"
                :stations="nearbyStations"
                :selected="station"
                @change="changeStation"
              />
            </template>
            <!-- Be transparent about interpolated data -->
            <template v-if="!station" v-slot:notice="{ sources }">
              <InterpolationNotice :place="meta.name" :sources="sources" :stations="nearbyStations" />
            </template>
          </Dashboard>
          <!-- Source picker in the sub-navbar (md and up), left of the date range -->
          <Teleport defer to="#location-bar-actions">
            <StationSelector
              class="location-bar-station d-none d-md-block"
              :place="meta.name"
              :stations="nearbyStations"
              :selected="station"
              align-end
              @change="changeStation"
            />
          </Teleport>
        </div>
        <div class="col-12 col-lg-4">
          <!-- Meta Data -->
          <Meta :data="meta" @loaded="nearbyStations = $event" />
          <!-- Attribution of the place data, link to correct it at the source -->
          <SourceNote
            v-if="meta.source"
            source="GeoNames"
            source-url="https://www.geonames.org"
            :edit-url="meta.source.url"
            :modified="meta.source.modified"
          />
          <!-- Ads -->
          <AdStickyTop />
        </div>
      </div>
    </div>
  </div>
  <NotFound v-else-if="notFound" />
  <div v-else-if="loadError" class="container my-5">
    <LoadError @retry="fetchMetaData" />
  </div>
</template>

<script lang="ts">
import { defineComponent, defineAsyncComponent, ref, computed } from 'vue';
import { useI18n } from 'vue-i18n';
import { useHead } from '@unhead/vue';
import { placeDescription, localizedUrl } from '~/seo/meta';
import { format } from 'date-fns';
import Navbar from '../components/LocationNavbar.vue';
import Meta from '../components/panels/Meta.vue';
import SourceNote from '../components/panels/SourceNote.vue';
import AdStickyTop from '~/components/AdStickyTop.vue';
import NotFound from '~/views/NotFound.vue';
import LoadError from '~/components/alerts/LoadError.vue';
import StationSelector from '~/components/StationSelector.vue';
import { fetchJson, ApiError } from '~/utils/api';
import { isStationId } from '~/utils/source';

/**
 * Async Components
 */
const Dashboard = defineAsyncComponent(() => import('~/components/dashboard/Dashboard.vue'));
const InterpolationNotice = defineAsyncComponent(() => import('~/components/dashboard/InterpolationNotice.vue'));

export default defineComponent({
  name: 'Place',

  components: {
    LoadError,
    StationSelector,
    Navbar,
    Meta,
    SourceNote,
    Dashboard,
    InterpolationNotice,
    AdStickyTop,
    NotFound
  },

  setup(): Record<string, any> {
    const { t, locale } = useI18n();

    // Place meta data (fetched on mount)
    const meta = ref<Record<string, any> | null>(null);

    // Set to true if the API does not know this place
    const notFound = ref(false);
    const loadError = ref(false);

    // Meta tags
    useHead({
      meta: computed(() => {
        if (notFound.value) {
          return [{ name: 'robots', content: 'noindex' }];
        }
        if (!meta.value?.id) {
          return [];
        }
        return [
          {
            name: 'description',
            content: placeDescription(meta.value.name, meta.value.country, locale.value)
          }
        ];
      }),
      link: computed(() =>
        meta.value?.id
          ? [
              {
                rel: 'canonical',
                href: localizedUrl(locale.value, `/place/${meta.value.id}`)
              }
            ]
          : []
      )
    });

    return { t, format, meta, notFound, loadError };
  },

  data(): Record<string, any> {
    return {
      nearbyStations: []
    };
  },

  computed: {
    /** Selected weather station (?s=); null: interpolated point data for the place */
    station(): string | null {
      const id = this.$route.query.s;
      return isStationId(id) ? id : null;
    }
  },

  async mounted(): Promise<void> {
    await this.fetchMetaData();
  },

  methods: {
    /**
     * Fetch place meta data
     */
    async fetchMetaData(): Promise<void> {
      this.loadError = false;
      this.$loading('meta');
      try {
        const data = await fetchJson(`${this.$placesApi}/app/places/${this.$route.params.id}?lang=${this.$locale}`);
        if (data?.data?.id) {
          this.meta = data.data;
        } else {
          this.notFound = true;
        }
      } catch (error) {
        // Unknown place: 404 page; offline, timeout or server error: retry
        if (error instanceof ApiError && error.status === 404) {
          this.notFound = true;
        } else {
          this.loadError = true;
        }
      } finally {
        this.$loaded('meta');
      }
    },

    updateNavbarItems(): void {
      (this.$refs as any).subnav.updateItems();
    },

    /** Switch the data source (null: interpolated point data); kept in the URL (?s=) */
    changeStation(station: string | null): void {
      if (station === this.station) return;
      // Sorted keys, like the dashboard's own query update (its push is then a duplicate, not a second entry)
      const raw: Record<string, any> = { ...this.$route.query, s: station ?? undefined };
      const query = Object.fromEntries(Object.keys(raw).sort().map((key) => [key, raw[key]]));
      this.$router.push({ query });
    }
  }
});
</script>
