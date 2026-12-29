<template>
  <aside class="interp-notice mt-3" :aria-label="t('title')">
    <!-- Collapsed by default: the title and a short summary stay visible -->
    <button
      type="button"
      class="interp-notice-toggle"
      :aria-expanded="expanded"
      aria-controls="interp-notice-details"
      @click="expanded = !expanded"
    >
      <icon :icon="['fas', 'circle-info']" class="interp-notice-icon" />
      <span class="interp-notice-heading">
        <strong class="interp-notice-title">{{ t('title') }}</strong>
        <span class="interp-notice-summary">{{ t('summary', { place }) }}</span>
      </span>
      <span class="interp-notice-more">
        <span class="d-none d-sm-inline">{{ expanded ? t('less') : t('more') }}</span>
        <icon :icon="['fas', 'chevron-down']" class="interp-notice-chevron" :class="{ open: expanded }" />
      </span>
    </button>
    <div v-show="expanded" id="interp-notice-details" class="interp-notice-body">
      <!-- The word "estimated" links to how the interpolation works -->
      <i18n-t keypath="text" tag="p" class="mb-0">
        <template #place>{{ place }}</template>
        <template #lapseRate>
          <router-link to="/docs/python/interpolation/lapse-rate-adjustment" class="interp-notice-link">{{
            t('lapseRate')
          }}</router-link>
        </template>
        <template #estimated>
          <router-link to="/docs/python/interpolation" class="interp-notice-link">{{ t('estimated') }}</router-link>
        </template>
      </i18n-t>
      <!-- Weather stations the data was interpolated from -->
      <div v-if="sourceStations.length" class="interp-notice-sources">
        <span class="interp-notice-label">{{ t('basedOn') }}</span>
        <router-link
          v-for="s in sourceStations"
          :key="s.id"
          :to="$lp(`/station/${s.id}`)"
          class="interp-notice-station"
          :title="s.name"
        >
          <span class="text-truncate">{{ s.name }}</span>
          <span v-if="s.distance !== null" class="interp-notice-distance">{{ s.distance }} km</span>
        </router-link>
      </div>
      <p class="interp-notice-hint mb-0">{{ t('hint') }}</p>
    </div>
  </aside>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { useI18n } from 'vue-i18n';

/**
 * Explains that a place's data is interpolated (Meteostat Point data) and names the weather
 * stations it was estimated from.
 */
const props = defineProps<{
  /** Name of the place */
  place: string;
  /** IDs of the weather stations the API used for the interpolation */
  sources: Array<string>;
  /** Nearby stations of the place (names and distances) */
  stations: Array<Record<string, any>>;
}>();
const { t } = useI18n();

/** Details (method, source stations) are collapsed by default */
const expanded = ref(false);

/** Source stations with name and distance (stations beyond the nearby list: ID only) */
const sourceStations = computed(() =>
  props.sources.map((id) => {
    const station = props.stations.find((s) => s.id === id);
    return {
      id,
      name: station?.name ?? id,
      distance: typeof station?.distance === 'number' ? Math.round(station.distance / 1000) : null
    };
  })
);
</script>

<style lang="scss" scoped>
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';
@import '~/style/variables';

.interp-notice {
  border: 1px solid rgba(var(--ms-primary-rgb), 0.2);
  border-radius: 12px;
  background: rgba(var(--ms-primary-rgb), 0.05);
  color: var(--ms-text);
  font-size: 0.875rem;
  line-height: 1.5;
}

.interp-notice-toggle {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  width: 100%;
  padding: 0.65rem 1rem;
  border: 0;
  border-radius: 12px;
  background: transparent;
  color: inherit;
  text-align: left;

  &:focus-visible {
    outline: 0;
    box-shadow: 0 0 0 3px rgba(var(--ms-primary-rgb), 0.2);
  }
}

.interp-notice-icon {
  flex-shrink: 0;
  color: $primary;
}

.interp-notice-heading {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  column-gap: 0.5rem;
  min-width: 0;
}

.interp-notice-title {
  color: var(--ms-ink);
  font-size: 0.9rem;
}

.interp-notice-summary {
  color: var(--ms-muted);
  font-size: 0.8rem;
}

.interp-notice-more {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  gap: 0.4rem;
  margin-left: auto;
  color: $primary;
  font-size: 0.8rem;
  font-weight: 500;
}

.interp-notice-chevron {
  font-size: 0.7rem;
  transition: transform 0.15s;

  &.open {
    transform: rotate(180deg);
  }
}

.interp-notice-body {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  min-width: 0;
  // Aligned with the title (icon width + gap)
  padding: 0 1rem 0.85rem 2.75rem;
}

.interp-notice-link {
  font-weight: 500;
}

.interp-notice-sources {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.35rem;
}

.interp-notice-label {
  margin-right: 0.15rem;
  color: var(--ms-muted);
  font-size: 0.8rem;
}

.interp-notice-station {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  max-width: 100%;
  padding: 0.15rem 0.5rem;
  border: 1px solid var(--ms-border);
  border-radius: 6px;
  background: #fff;
  color: var(--ms-text);
  font-size: 0.8rem;
  text-decoration: none;

  &:hover {
    border-color: var(--ms-border-strong);
    color: var(--ms-ink);
  }
}

.interp-notice-distance {
  flex-shrink: 0;
  color: var(--ms-muted);
  font-size: 0.72rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.interp-notice-hint {
  color: var(--ms-muted);
  font-size: 0.8rem;
}
</style>

<i18n lang="json">
{
  "en": {
    "summary": "Estimated from nearby weather stations.",
    "more": "Details",
    "less": "Less",
    "title": "Interpolated data",
    "text": "There are no measurements for {place} itself. The data on this page is {estimated} from nearby weather stations: if a station is close enough, its values are used directly; otherwise, the values of several stations are weighted by distance. Temperatures are corrected for differences in elevation using a {lapseRate} (the rate at which temperature changes with altitude). Estimates can differ from actual conditions, especially in complex terrain or where stations are far away.",
    "basedOn": "Based on:",
    "hint": "To see the actual measurements of a single station, change the data source.",
    "estimated": "estimated",
    "lapseRate": "lapse rate"
  },
  "de": {
    "summary": "Geschätzt aus Wetterstationen in der Nähe.",
    "more": "Details",
    "less": "Weniger",
    "title": "Interpolierte Daten",
    "text": "Für {place} selbst gibt es keine Messungen. Die Daten auf dieser Seite werden aus Wetterstationen in der Nähe {estimated}: Ist eine Station nah genug, werden ihre Werte direkt verwendet; andernfalls werden die Werte mehrerer Stationen nach Entfernung gewichtet. Temperaturen werden mithilfe eines {lapseRate} (der Temperaturänderung mit der Höhe) an Höhenunterschiede angepasst. Die Schätzungen können von den tatsächlichen Bedingungen abweichen, besonders in komplexem Gelände oder wenn die Stationen weit entfernt sind.",
    "basedOn": "Basierend auf:",
    "hint": "Um die tatsächlichen Messungen einer einzelnen Station zu sehen, ändern Sie die Datenquelle.",
    "estimated": "geschätzt",
    "lapseRate": "vertikalen Temperaturgradienten"
  },
  "it": {
    "summary": "Stimati dalle stazioni meteo vicine.",
    "more": "Dettagli",
    "less": "Meno",
    "title": "Dati interpolati",
    "text": "Non ci sono misurazioni per {place} stessa. I dati di questa pagina sono {estimated} dalle stazioni meteo vicine: se una stazione è abbastanza vicina, i suoi valori vengono usati direttamente; altrimenti, i valori di più stazioni vengono ponderati in base alla distanza. Le temperature sono corrette per le differenze di altitudine tramite il {lapseRate} (la variazione della temperatura con la quota). Le stime possono differire dalle condizioni reali, soprattutto in terreni complessi o dove le stazioni sono lontane.",
    "basedOn": "Basati su:",
    "hint": "Per vedere le misurazioni effettive di una singola stazione, cambia la fonte dei dati.",
    "estimated": "stimati",
    "lapseRate": "gradiente termico verticale"
  },
  "es": {
    "summary": "Estimados a partir de estaciones meteorológicas cercanas.",
    "more": "Detalles",
    "less": "Menos",
    "title": "Datos interpolados",
    "text": "No hay mediciones para {place} en sí. Los datos de esta página se {estimated} a partir de estaciones meteorológicas cercanas: si una estación está lo bastante cerca, se usan sus valores directamente; si no, los valores de varias estaciones se ponderan según la distancia. Las temperaturas se corrigen según las diferencias de altitud mediante el {lapseRate} (la variación de la temperatura con la altura). Las estimaciones pueden diferir de las condiciones reales, sobre todo en terrenos complejos o donde las estaciones están lejos.",
    "basedOn": "Basados en:",
    "hint": "Para ver las mediciones reales de una sola estación, cambia la fuente de datos.",
    "estimated": "estiman",
    "lapseRate": "gradiente térmico vertical"
  },
  "nl": {
    "summary": "Geschat op basis van weerstations in de buurt.",
    "more": "Details",
    "less": "Minder",
    "title": "Geïnterpoleerde gegevens",
    "text": "Voor {place} zelf zijn er geen metingen. De gegevens op deze pagina worden {estimated} op basis van weerstations in de buurt: ligt een station dichtbij genoeg, dan worden de waarden ervan direct gebruikt; anders worden de waarden van meerdere stations gewogen naar afstand. Temperaturen worden voor hoogteverschillen gecorrigeerd met een {lapseRate} (de verandering van de temperatuur met de hoogte). Schattingen kunnen afwijken van de werkelijke omstandigheden, vooral in complex terrein of waar stations ver weg liggen.",
    "basedOn": "Gebaseerd op:",
    "hint": "Wijzig de gegevensbron om de werkelijke metingen van één station te zien.",
    "estimated": "geschat",
    "lapseRate": "verticale temperatuurgradiënt"
  },
  "fr": {
    "summary": "Estimées à partir des stations météo proches.",
    "more": "Détails",
    "less": "Moins",
    "title": "Données interpolées",
    "text": "Il n'y a pas de mesures pour {place} même. Les données de cette page sont {estimated} à partir des stations météo proches : si une station est assez proche, ses valeurs sont utilisées directement ; sinon, les valeurs de plusieurs stations sont pondérées selon la distance. Les températures sont corrigées des différences d'altitude à l'aide du {lapseRate} (la variation de la température avec l'altitude). Les estimations peuvent différer des conditions réelles, surtout en terrain complexe ou lorsque les stations sont éloignées.",
    "basedOn": "Basées sur :",
    "hint": "Pour voir les mesures réelles d'une seule station, changez la source des données.",
    "estimated": "estimées",
    "lapseRate": "gradient thermique vertical"
  },
  "pt": {
    "summary": "Estimados a partir de estações meteorológicas próximas.",
    "more": "Detalhes",
    "less": "Menos",
    "title": "Dados interpolados",
    "text": "Não existem medições para {place} propriamente dita. Os dados desta página são {estimated} a partir de estações meteorológicas próximas: se uma estação estiver suficientemente perto, os seus valores são usados diretamente; caso contrário, os valores de várias estações são ponderados pela distância. As temperaturas são corrigidas para as diferenças de altitude através do {lapseRate} (a variação da temperatura com a altitude). As estimativas podem diferir das condições reais, sobretudo em terreno complexo ou onde as estações estão longe.",
    "basedOn": "Com base em:",
    "hint": "Para ver as medições reais de uma única estação, altere a fonte dos dados.",
    "estimated": "estimados",
    "lapseRate": "gradiente térmico vertical"
  },
  "ru": {
    "summary": "Рассчитаны по ближайшим метеостанциям.",
    "more": "Подробнее",
    "less": "Свернуть",
    "title": "Интерполированные данные",
    "text": "Для {place} нет собственных измерений. Данные на этой странице {estimated} по ближайшим метеостанциям: если станция находится достаточно близко, используются её значения; иначе значения нескольких станций взвешиваются по расстоянию. Температура корректируется с учётом разницы высот с помощью {lapseRate} (изменения температуры с высотой). Оценки могут отличаться от фактических условий, особенно в сложном рельефе или при большом удалении станций.",
    "basedOn": "На основе:",
    "hint": "Чтобы увидеть фактические измерения одной станции, измените источник данных.",
    "estimated": "рассчитаны",
    "lapseRate": "вертикального температурного градиента"
  }
}
</i18n>
