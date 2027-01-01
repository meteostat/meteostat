<template>
  <div class="dropdown station-selector">
    <button
      class="btn btn-light d-flex align-items-center station-selector-btn"
      type="button"
      data-bs-toggle="dropdown"
      aria-expanded="false"
      :title="t('title')"
      :aria-label="`${t('title')}: ${label}`"
    >
      <icon :icon="['fas', selected ? 'map-marker-alt' : 'crosshairs']" />
      <span class="station-selector-name text-truncate ms-2">{{ label }}</span>
    </button>
    <ul class="dropdown-menu station-selector-list" :class="{ 'dropdown-menu-end': alignEnd }">
      <!-- Interpolated data for the place itself (default) -->
      <li>
        <a
          class="dropdown-item station-selector-point"
          :class="{ active: !selected }"
          href="#"
          @click.prevent="emit('change', null)"
        >
          <span class="d-flex align-items-center">
            <icon :icon="['fas', 'crosshairs']" class="me-2" />
            <strong class="text-truncate">{{ t('interpolated') }}</strong>
          </span>
          <small>{{ t('interpolatedHelp', { place }) }}</small>
        </a>
      </li>
      <li><hr class="dropdown-divider" /></li>
      <!-- Measurements of a single nearby station -->
      <li class="station-selector-help">
        <strong>{{ t('stations') }}</strong>
        <span>{{ t('stationsHelp', { place }) }}</span>
      </li>
      <li v-for="s in stations" :key="s.id">
        <a
          class="dropdown-item d-flex align-items-center"
          :class="{ active: s.id === selected }"
          href="#"
          @click.prevent="emit('change', s.id)"
        >
          <span class="d-inline-block text-truncate me-3">
            {{ s.name }}
          </span>
          <span class="station-selector-distance ms-auto">{{ distance(s.distance / 1000) }}</span>
        </a>
      </li>
    </ul>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import { useFormat } from '~/components/location/format';

/**
 * Picks the source of a place's data: interpolated point data for the place itself (default),
 * or the measurements of one of the nearby weather stations.
 */
const props = defineProps<{
  /** Name of the place, for the explanation */
  place: string;
  stations: Array<{ id: string; name: string; distance: number }>;
  /** ID of the selected station; null: interpolated point data */
  selected: string | null;
  /** Open the menu towards the left (near the right edge of the page) */
  alignEnd?: boolean;
}>();
const emit = defineEmits<{ change: [station: string | null] }>();
const { t } = useI18n();
const { distance } = useFormat();

const label = computed(() =>
  props.selected
    ? (props.stations.find((s) => s.id === props.selected)?.name ?? props.selected)
    : t('interpolated')
);
</script>

<style lang="scss" scoped>
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

.station-selector {
  min-width: 0;
}

.station-selector-btn {
  max-width: 100%;
  height: 38px;
  white-space: nowrap;
  // Generate the caret automatically
  @include caret();

  // Phones: only the icon
  @include media-breakpoint-down(md) {
    &::after {
      display: none;
    }
  }
}

.station-selector-name {
  display: inline-block;
  max-width: 160px;

  // Phones: the tabs need the space, the icon tells whether a station is selected
  @include media-breakpoint-down(md) {
    display: none;
  }

  // Tablets: the sub-navbar also holds the tabs and the date range
  @include media-breakpoint-only(md) {
    max-width: 120px;
  }

  @include media-breakpoint-up(lg) {
    max-width: 200px;
  }
}

.station-selector-list {
  width: auto;
  min-width: 260px;
  max-width: min(320px, 90vw);
}

.station-selector-help {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  padding: 0.35rem 1rem 0.25rem;
  color: var(--ms-muted);
  font-size: 0.8rem;
  line-height: 1.45;
  white-space: normal;

  strong {
    color: var(--ms-ink);
    font-size: 0.85rem;
  }
}

.station-selector-point {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  white-space: normal;

  small {
    color: var(--ms-muted);
    font-size: 0.78rem;
    line-height: 1.4;
  }

  &.active small {
    color: inherit;
    opacity: 0.85;
  }
}

.station-selector-distance {
  flex-shrink: 0;
  padding: 0.15rem 0.4rem;
  border-radius: 5px;
  background: var(--ms-surface-2);
  color: var(--ms-muted);
  font-size: 0.72rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.dropdown-item.active .station-selector-distance {
  background: rgba(var(--ms-primary-rgb), 0.12);
  color: inherit;
}
</style>

<i18n lang="json">
{
  "en": {
    "title": "Data source",
    "interpolated": "Interpolated",
    "interpolatedHelp": "Estimated for {place} from the measurements of nearby weather stations.",
    "stations": "Weather stations",
    "stationsHelp": "Actual measurements of a single station near {place}."
  },
  "de": {
    "title": "Datenquelle",
    "interpolated": "Interpoliert",
    "interpolatedHelp": "Für {place} geschätzt aus den Messungen von Wetterstationen in der Nähe.",
    "stations": "Wetterstationen",
    "stationsHelp": "Tatsächliche Messungen einer einzelnen Station in der Nähe von {place}."
  },
  "it": {
    "title": "Fonte dei dati",
    "interpolated": "Interpolati",
    "interpolatedHelp": "Stimati per {place} dalle misurazioni delle stazioni meteo vicine.",
    "stations": "Stazioni meteo",
    "stationsHelp": "Misurazioni effettive di una singola stazione vicino a {place}."
  },
  "es": {
    "title": "Fuente de datos",
    "interpolated": "Interpolados",
    "interpolatedHelp": "Estimados para {place} a partir de las mediciones de estaciones meteorológicas cercanas.",
    "stations": "Estaciones meteorológicas",
    "stationsHelp": "Mediciones reales de una sola estación cerca de {place}."
  },
  "nl": {
    "title": "Gegevensbron",
    "interpolated": "Geïnterpoleerd",
    "interpolatedHelp": "Geschat voor {place} op basis van de metingen van weerstations in de buurt.",
    "stations": "Weerstations",
    "stationsHelp": "Werkelijke metingen van één station in de buurt van {place}."
  },
  "fr": {
    "title": "Source des données",
    "interpolated": "Interpolées",
    "interpolatedHelp": "Estimées pour {place} à partir des mesures des stations météo proches.",
    "stations": "Stations météo",
    "stationsHelp": "Mesures réelles d'une seule station proche de {place}."
  },
  "pt": {
    "title": "Fonte dos dados",
    "interpolated": "Interpolados",
    "interpolatedHelp": "Estimados para {place} a partir das medições de estações meteorológicas próximas.",
    "stations": "Estações meteorológicas",
    "stationsHelp": "Medições reais de uma única estação perto de {place}."
  },
  "ru": {
    "title": "Источник данных",
    "interpolated": "Интерполяция",
    "interpolatedHelp": "Оценка для {place} по измерениям ближайших метеостанций.",
    "stations": "Метеостанции",
    "stationsHelp": "Фактические измерения одной метеостанции рядом с {place}."
  }
}
</i18n>
