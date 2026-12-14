<template>
  <div class="card meta-card">
    <ul class="list-group list-group-flush">
      <li class="list-group-item p-0 meta-map">
        <Map :lat="data.location.latitude" :lon="data.location.longitude" />
        <!-- The location on the weather map -->
        <router-link :to="{ path: $lp('/maps'), query: weatherMapQuery }" class="meta-map-link">
          <icon :icon="['fas', 'map-marker-alt']" />
          {{ t('weatherMap') }}
        </router-link>
      </li>
      <li v-if="data.country" class="list-group-item d-flex">
        {{ t('country') }}:
        <span class="meta-value ms-auto d-flex align-items-center">{{ data.country }}</span>
      </li>
      <li v-if="data.region" class="list-group-item d-flex">
        {{ t('region') }}:
        <span class="meta-value ms-auto d-flex align-items-center">{{ data.region }}</span>
      </li>
      <li class="list-group-item d-flex">
        {{ t('elevation') }}:
        <span class="meta-value ms-auto d-flex align-items-center">{{ data.location.elevation }} m</span>
      </li>
      <li v-if="data.timezone" class="list-group-item d-flex">
        {{ t('timezone') }}:
        <span class="meta-value ms-auto d-flex align-items-center">{{ data.timezone }}</span>
      </li>
      <li class="list-group-item d-flex">
        {{ t('coordinates') }}:
        <span class="meta-value ms-auto d-flex align-items-center">
          <a
            :href="`//www.google.com/maps/place/${data.location.latitude},${data.location.longitude}`"
            target="_blank"
            class="meta-link"
          >
            {{ data.location.latitude }}, {{ data.location.longitude }}
          </a>
        </span>
      </li>
      <li v-if="data.identifier" class="list-group-item meta-heading">
        <small>{{ t('stationIdentifiers') }}</small>
      </li>
      <li v-if="data.identifier" class="list-group-item d-flex">
        Meteostat:
        <code class="meta-id ms-auto">{{ data.id }}</code>
      </li>
      <li v-if="data.identifier" class="list-group-item d-flex">
        {{ t('national') }}:
        <code class="meta-id ms-auto">{{ data.identifier.national || '/' }}</code>
      </li>
      <li v-if="data.identifier" class="list-group-item d-flex">
        WMO:
        <code class="meta-id ms-auto">{{ data.identifier.wmo || '/' }}</code>
      </li>
      <li v-if="data.identifier" class="list-group-item d-flex">
        ICAO:
        <code class="meta-id ms-auto">{{ data.identifier.icao || '/' }}</code>
      </li>
      <li v-if="data.inventory" class="list-group-item meta-heading">
        <small>{{ t('inventory') }}</small>
      </li>
      <li v-if="data.inventory" class="list-group-item d-flex align-items-center">
        {{ t('hourly') }}:
        <span class="ms-auto">
          <template v-if="data.inventory.hourly.start">
            <small class="text-muted">
              {{ format(parseISO(data.inventory.hourly.start), t('dateFormat')) }} -
              {{ format(parseISO(data.inventory.hourly.end), t('dateFormat')) }}
            </small>
            <span class="meta-dot ok ms-2" />
          </template>
          <template v-else>
            <span class="meta-dot none ms-auto" />
          </template>
        </span>
      </li>
      <li v-if="data.inventory" class="list-group-item d-flex align-items-center">
        {{ t('daily') }}:
        <span class="ms-auto">
          <template v-if="data.inventory.daily.start">
            <small class="text-muted">
              {{ format(parseISO(data.inventory.daily.start), t('dateFormat')) }} -
              {{ format(parseISO(data.inventory.daily.end), t('dateFormat')) }}
            </small>
            <span class="meta-dot ok ms-2" />
          </template>
          <template v-else>
            <span class="meta-dot none ms-auto" />
          </template>
        </span>
      </li>
      <li class="list-group-item meta-heading">
        <small>{{ t('nearbyStations') }}</small>
      </li>
      <li v-if="stationsError" class="list-group-item d-flex align-items-center">
        <span class="text-truncate">{{ t('$phrases.loadError') }}</span>
        <button type="button" class="btn btn-light btn-sm ms-3 flex-shrink-0" @click="fetchStations">
          {{ t('$phrases.retry') }}
        </button>
      </li>
      <router-link
        v-for="station in stations"
        :key="station.id"
        :to="$lp(`/station/${station.id}`)"
        class="list-group-item list-group-item-action d-flex align-items-center"
      >
        <span class="text-truncate">{{ station.name }}</span>
        <span class="ms-auto text-nowrap">
          <code class="meta-id">
            {{ station.id }}
          </code>
        </span>
      </router-link>
    </ul>
  </div>
</template>

<script lang="ts">
import { useI18n } from 'vue-i18n';
import { format, parseISO } from 'date-fns';
import Map from './Map.vue';
import { fetchJson } from '~/utils/api';
import { locationQuery } from '~/components/maps/view';

export default {
  name: 'Meta',

  emits: ['loaded', 'error'],

  components: {
    Map
  },

  props: {
    data: {
      type: Object,
      default: null
    }
  },

  setup(): Record<string, any> {
    const { t } = useI18n();

    return { t, format, parseISO };
  },

  data() {
    return {
      stations: [],
      stationsError: false
    };
  },

  computed: {
    /** Weather map centered on the location, with a marker (zoom 8: regional view) */
    weatherMapQuery(): Record<string, string> {
      return locationQuery(this.data.location.latitude, this.data.location.longitude, 8);
    }
  },

  mounted() {
    this.fetchStations();
  },

  methods: {
    /** Nearby stations; place pages pick their station from this list */
    async fetchStations(): Promise<void> {
      this.stationsError = false;
      try {
        const data = await fetchJson(
          `${this.$api}/app/nearby?lat=${this.data.location.latitude}&lon=${this.data.location.longitude}&lang=${this.$locale}&limit=7`
        );
        this.stations = data.data;
        this.$emit('loaded', this.stations);
      } catch {
        this.stationsError = true;
        this.$emit('error');
      }
    }
  }
};
</script>

<i18n lang="json" src="./Meta.i18n.json"></i18n>

<style lang="scss" scoped>
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

.meta-map {
  position: relative;
  // Leaflet panes use z-index up to 1000: keep the link above them
  isolation: isolate;
}

.meta-map-link {
  position: absolute;
  top: 0.6rem;
  right: 0.6rem;
  z-index: 1001;
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.35rem 0.7rem;
  border: 1px solid var(--ms-border);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.96);
  box-shadow: var(--ms-shadow);
  color: var(--ms-ink);
  font-size: 0.8rem;
  font-weight: 600;
  text-decoration: none;

  svg {
    color: var(--ms-primary);
  }

  &:hover {
    border-color: var(--ms-border-strong);
    color: var(--ms-ink);
  }

  &:focus-visible {
    outline: 2px solid var(--ms-primary);
    outline-offset: 2px;
  }
}

.meta-card {
  overflow: hidden;
  border: 1px solid var(--ms-border);
  border-radius: var(--ms-radius-lg);
  background: #fff;
  box-shadow: var(--ms-shadow-sm);

  .list-group-item {
    padding: 0.6rem 1.1rem;
    border-color: var(--ms-border);
    color: var(--ms-muted);
    font-size: 0.875rem;
  }

  .list-group-item-action {
    color: var(--ms-text);

    &:hover {
      background: var(--ms-surface);
      color: var(--ms-ink);
    }
  }
}

.meta-value {
  color: var(--ms-ink);
  font-weight: 500;
}

.meta-link {
  color: var(--ms-ink);
  text-decoration: none;

  &:hover {
    color: $primary;
  }
}

/* Group labels (identifiers, availability, nearby stations) */
.meta-card .meta-heading {
  padding-top: 1rem;
  padding-bottom: 0.4rem;
  border-bottom: 0;

  small {
    color: var(--ms-subtle);
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
  }

  + .list-group-item {
    border-top: 0;
  }
}

.meta-id {
  display: inline-block;
  padding: 0.15rem 0.4rem;
  border: 1px solid var(--ms-border);
  border-radius: 5px;
  background: var(--ms-surface);
  color: var(--ms-text);
  font-family: var(--ms-mono);
  font-size: 0.72rem;
  font-weight: 500;
  line-height: 1.3;
  vertical-align: middle;
}

.meta-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  vertical-align: middle;

  &.ok {
    background: $success;
    box-shadow: 0 0 0 3px rgba($success, 0.15);
  }

  &.none {
    background: $danger;
    box-shadow: 0 0 0 3px rgba($danger, 0.15);
  }
}
</style>
