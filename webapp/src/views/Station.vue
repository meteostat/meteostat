<template>
  <div v-if="meta?.id">
    <!-- Navbar -->
    <Navbar :id="meta.id" ref="subnav" type="station" :name="getLocaleName" :country="meta.country" />
    <!-- Content -->
    <div class="container my-3 my-lg-4">
      <div class="row gy-4">
        <div class="col-12 col-lg-8">
          <!-- Dashboard -->
          <Dashboard
            :name="meta.name[$locale] || meta.name['en']"
            :station="meta.id"
            :lat="meta.location.latitude"
            :lon="meta.location.longitude"
            :tz="meta.timezone"
            @loaded="updateNavbarItems()"
          />
        </div>
        <div class="col-12 col-lg-4">
          <!-- Meta Data -->
          <Meta :data="{ ...meta, name: getLocaleName }" />
          <!-- Source of the station meta data, link to correct it -->
          <SourceNote
            source="GitHub"
            :source-url="`${STATIONS_REPO}/commits/main/stations/${meta.id}.json`"
            :edit-url="`${STATIONS_REPO}/edit/main/stations/${meta.id}.json`"
            :modified="stationModified"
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
import { stationDescription, stationName, localizedUrl } from '~/seo/meta';
import { format } from 'date-fns';
import Navbar from '~/components/LocationNavbar.vue';
import Meta from '~/components/panels/Meta.vue';
import SourceNote from '~/components/panels/SourceNote.vue';
import AdStickyTop from '~/components/AdStickyTop.vue';
import NotFound from '~/views/NotFound.vue';
import LoadError from '~/components/alerts/LoadError.vue';
import { fetchJson, ApiError } from '~/utils/api';

/** Station meta data: one JSON file per station */
const STATIONS_REPO = 'https://github.com/meteostat/weather-stations';

/**
 * Async Components
 */
const Dashboard = defineAsyncComponent(() => import('~/components/dashboard/Dashboard.vue'));

export default defineComponent({
  name: 'Station',

  components: {
    LoadError,
    Navbar,
    Meta,
    SourceNote,
    Dashboard,
    AdStickyTop,
    NotFound
  },

  setup(): Record<string, any> {
    // Translations
    const { t, locale } = useI18n();

    // Station meta data (fetched on mount)
    const meta = ref<Record<string, any> | null>(null);

    // Set to true if the API does not know this station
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
            content: stationDescription(stationName(meta.value.name, locale.value), meta.value.country, locale.value)
          }
        ];
      }),
      link: computed(() =>
        meta.value?.id
          ? [
              {
                rel: 'canonical',
                href: localizedUrl(locale.value, `/station/${meta.value.id}`)
              }
            ]
          : []
      )
    });

    return { t, format, meta, notFound, loadError, STATIONS_REPO };
  },

  data(): Record<string, any> {
    return {
      nearbyStations: [],
      /** Date of the last commit to the station's file (GitHub API; null if unknown) */
      stationModified: null
    };
  },

  computed: {
    getLocaleName() {
      return this.meta.name[this.$locale] || this.meta.name['en'];
    }
  },

  async mounted(): Promise<void> {
    await this.fetchMetaData();
  },

  methods: {
    /**
     * Fetch station meta data
     */
    async fetchMetaData(): Promise<void> {
      this.loadError = false;
      this.$loading('meta');
      try {
        const data = await fetchJson(`${this.$api}/app/proxy/stations/meta?id=${this.$route.params.id}`);
        if (data?.data?.id) {
          this.meta = data.data;
          this.fetchModified(data.data.id);
        } else {
          this.notFound = true;
        }
      } catch (error) {
        // Unknown station: 404 page; offline, timeout or server error: retry
        if (error instanceof ApiError && error.status === 404) {
          this.notFound = true;
        } else {
          this.loadError = true;
        }
      } finally {
        this.$loaded('meta');
      }
    },

    /**
     * Last change of the station's file in the weather-stations repository. Anonymous GitHub API
     * requests are limited (60 per hour and IP): on any error, the date is left out.
     */
    async fetchModified(id: string): Promise<void> {
      try {
        const url = `https://api.github.com/repos/meteostat/weather-stations/commits?path=stations/${encodeURIComponent(id)}.json&per_page=1`;
        const response = await fetch(url, { signal: AbortSignal.timeout(5000) });
        if (!response.ok) return;
        const commits = await response.json();
        this.stationModified = commits?.[0]?.commit?.committer?.date ?? null;
      } catch {
        // No date
      }
    },

    updateNavbarItems(): void {
      (this.$refs as any).subnav.updateItems();
    }
  }
});
</script>
