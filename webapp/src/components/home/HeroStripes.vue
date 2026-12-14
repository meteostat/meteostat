<template>
  <div
    class="stripes"
    @mouseenter="hovered = true"
    @mouseleave="hovered = false"
    @focusin="focused = ($event.target as HTMLElement).matches(':focus-visible')"
    @focusout="focused = false"
  >
    <figure class="stripes-card">
      <figcaption class="stripes-head">
        <Transition name="stripes-fade" mode="out-in">
          <span :key="current.key" class="stripes-title">{{ t(`cities.${current.key}`) }}</span>
        </Transition>
        <span class="stripes-subtitle">{{ t('subtitle', { first, last }) }}</span>
      </figcaption>

      <div
        class="stripes-bars"
        role="img"
        :aria-label="t('aria', { city: t(`cities.${current.key}`), first, last, change: current.change })"
      >
        <span
          v-for="(bar, i) in current.bars"
          :key="bar.year"
          class="stripes-bar"
          :style="{ background: bar.color, transitionDelay: `${i * 6}ms` }"
          :title="bar.tavg === null ? `${bar.year}: ${t('$phrases.noData')}` : `${bar.year}: ${formatTemp(bar.tavg)}`"
        />
      </div>
      <div class="stripes-axis">
        <span>{{ first }}</span>
        <span>{{ last }}</span>
      </div>

      <div class="stripes-foot">
        <Transition name="stripes-fade" mode="out-in">
          <span :key="current.key" class="stripes-change">
            <icon
              :icon="['fas', current.warmer ? 'arrow-up' : 'arrow-down']"
              :class="current.warmer ? 'warmer' : 'cooler'"
            />
            <strong>{{ current.change }}</strong>
            {{ t('changeLabel', { from: recentFrom, to: last }) }}
          </span>
        </Transition>
        <router-link :to="$lp(`/station/${current.station}`)" class="stripes-link">
          {{ t('explore') }}
          <icon :icon="['fas', 'arrow-right']" />
        </router-link>
      </div>
    </figure>

    <!-- Station switcher: one segment per station, the active one fills up until the next -->
    <div class="stripes-nav" role="tablist" :aria-label="t('stations')">
      <button
        v-for="(station, i) in stations"
        :key="station.key"
        type="button"
        role="tab"
        class="stripes-nav-item"
        :class="{ active: i === index, running: i === index && autoplay && !paused }"
        :aria-selected="i === index"
        :aria-label="t(`cities.${station.key}`)"
        :style="{ '--duration': `${INTERVAL}ms` }"
        @click="select(i)"
      >
        <span :key="`${i}-${cycle}`" class="stripes-nav-fill" />
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import data from '~/data/stripes.json';

/**
 * Warming stripes (after Ed Hawkins' #ShowYourStripes) for five stations around the world, one
 * after the other: one bar per year, coloured by the difference between the annual mean
 * temperature and the station's 1961–1990 average. Data: src/data/stripes.json, generated from
 * Meteostat monthly data by scripts/stripes.ts.
 */
const { t, n } = useI18n();

const BASELINE = [1961, 1990];
/** Recent period compared with the baseline: the last ten years */
const RECENT_YEARS = 10;
/** Time per station */
const INTERVAL = 6000;

// 16-step diverging palette (ColorBrewer Blues/Reds), cold to warm
const PALETTE = [
  '#08306b',
  '#08519c',
  '#2171b5',
  '#4292c6',
  '#6baed6',
  '#9ecae1',
  '#c6dbef',
  '#deebf7',
  '#fee0d2',
  '#fcbba1',
  '#fc9272',
  '#fb6a4a',
  '#ef3b2c',
  '#cb181d',
  '#a50f15',
  '#67000d'
];
const NO_DATA = '#e4e8ee';

const mean = (values: number[]) => values.reduce((sum, v) => sum + v, 0) / values.length;
const formatTemp = (value: number) => `${n(value, { maximumFractionDigits: 1, minimumFractionDigits: 1 })} °C`;

const years = Object.keys(data[0].tavg).map(Number);
const first = years[0];
const last = years[years.length - 1];
const recentFrom = last - RECENT_YEARS + 1;

const stations = data.map(({ key, station, tavg }) => {
  const values = Object.entries(tavg as Record<string, number | null>).map(([year, value]) => ({
    year: Number(year),
    tavg: value
  }));
  const known = (from: number, to: number) =>
    values.filter((v) => v.year >= from && v.year <= to && v.tavg !== null).map((v) => v.tavg as number);

  const baseline = known(BASELINE[0], BASELINE[1]);
  const baselineMean = mean(baseline);
  // The colour scale spans ±2.6 standard deviations around the baseline, as in the original stripes
  const range = 2.6 * Math.sqrt(mean(baseline.map((v) => (v - baselineMean) ** 2)));
  const bars = values.map(({ year, tavg: value }) => {
    if (value === null) return { year, tavg: null, color: NO_DATA };
    const position = ((value - baselineMean) / range + 1) / 2;
    const step = Math.min(PALETTE.length - 1, Math.max(0, Math.floor(position * PALETTE.length)));
    return { year, tavg: value, color: PALETTE[step] };
  });

  const delta = mean(known(recentFrom, last)) - baselineMean;
  const change = `${delta >= 0 ? '+' : '−'}${n(Math.abs(delta), { maximumFractionDigits: 1, minimumFractionDigits: 1 })} °C`;
  return { key, station, bars, change, warmer: delta >= 0 };
});

/* Rotation ------------------------------------------------------------------ */
const index = ref(0);
const current = computed(() => stations[index.value]);
const hovered = ref(false);
/** Keyboard focus only: a mouse click on a segment shouldn't keep the rotation paused */
const focused = ref(false);
const paused = computed(() => hovered.value || focused.value);
/** Off for users who prefer reduced motion (they can still switch by hand) */
const autoplay = ref(false);
/** Restarts the progress animation of the active segment */
const cycle = ref(0);
let timer: ReturnType<typeof setTimeout> | undefined;

function schedule() {
  clearTimeout(timer);
  if (!autoplay.value || paused.value) return;
  timer = setTimeout(() => select((index.value + 1) % stations.length), INTERVAL);
}

function select(i: number) {
  index.value = i;
  cycle.value++;
  schedule();
}

watch(paused, (isPaused) => {
  // Resume with a full interval, so the progress bar and the timer agree
  if (!isPaused) cycle.value++;
  schedule();
});

onMounted(() => {
  autoplay.value = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  schedule();
});
onBeforeUnmount(() => clearTimeout(timer));
</script>

<style lang="scss" scoped>
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

.stripes {
  max-width: 560px;

  @include media-breakpoint-up(lg) {
    max-width: none;
  }
}

.stripes-card {
  margin: 0;
  padding: 1.1rem 1.1rem 0.9rem;
  border: 1px solid var(--ms-border);
  border-radius: 16px;
  background: #fff;
  box-shadow:
    0 24px 60px -24px rgba(15, 27, 45, 0.35),
    0 2px 6px rgba(15, 27, 45, 0.06);
}

.stripes-head {
  display: flex;
  flex-direction: column;
  margin-bottom: 0.9rem;
}

.stripes-title {
  color: var(--ms-ink);
  font-size: 1.05rem;
  font-weight: 650;
}

.stripes-subtitle {
  color: var(--ms-muted);
  font-size: 0.85rem;
}

.stripes-bars {
  display: flex;
  height: 200px;
  overflow: hidden;
  border-radius: 10px;

  @include media-breakpoint-up(lg) {
    height: 260px;
  }
}

.stripes-bar {
  flex: 1 1 0;
  // Recolours as a wave from left to right when the station changes (delay set per bar)
  transition: background-color 0.5s ease;

  @media (prefers-reduced-motion: reduce) {
    transition: none;
  }
}

.stripes-axis {
  display: flex;
  justify-content: space-between;
  margin-top: 0.4rem;
  color: var(--ms-subtle);
  font-size: 0.75rem;
  font-variant-numeric: tabular-nums;
}

.stripes-foot {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 1rem;
  align-items: center;
  justify-content: space-between;
  margin-top: 0.75rem;
  padding-top: 0.75rem;
  border-top: 1px solid var(--ms-border);
  font-size: 0.8rem;
}

.stripes-change {
  color: var(--ms-muted);

  strong {
    margin: 0 0.2rem 0 0.15rem;
    color: var(--ms-ink);
    font-weight: 650;
  }

  .warmer {
    color: $red-700;
  }

  .cooler {
    color: $blue-700;
  }
}

.stripes-link {
  display: inline-flex;
  gap: 0.35rem;
  align-items: center;
  color: var(--ms-primary);
  font-weight: 600;
  text-decoration: none;

  svg {
    font-size: 0.7rem;
    transition: transform 0.15s;
  }

  &:hover svg {
    transform: translateX(2px);
  }
}

/* Switcher ------------------------------------------------------------------- */
.stripes-nav {
  display: flex;
  gap: 0.4rem;
  justify-content: center;
  margin-top: 1rem;
}

.stripes-nav-item {
  position: relative;
  width: 2.25rem;
  height: 1rem;
  padding: 0;
  border: 0;
  background: transparent;

  // Visible track, with a larger hit area around it
  &::before,
  .stripes-nav-fill {
    content: '';
    position: absolute;
    top: 50%;
    left: 0;
    height: 4px;
    margin-top: -2px;
    border-radius: 2px;
  }

  &::before {
    right: 0;
    background: var(--ms-border-strong);
  }

  .stripes-nav-fill {
    width: 0;
    background: var(--ms-primary);
  }

  &.active .stripes-nav-fill {
    width: 100%;
  }

  &.running .stripes-nav-fill {
    animation: stripes-progress var(--duration) linear;
  }

  &:focus-visible {
    outline: 2px solid rgba(var(--ms-primary-rgb), 0.5);
    outline-offset: 2px;
    border-radius: 4px;
  }
}

@keyframes stripes-progress {
  from {
    width: 0;
  }
  to {
    width: 100%;
  }
}

.stripes-fade-enter-active,
.stripes-fade-leave-active {
  transition: opacity 0.2s;
}

.stripes-fade-enter-from,
.stripes-fade-leave-to {
  opacity: 0;
}
</style>

<i18n lang="json">
{
  "en": {
    "subtitle": "Annual mean temperature, {first}–{last}",
    "aria": "Warming stripes for {city}, {first} to {last}: {change} in the last ten years compared with 1961–1990",
    "explore": "Explore the station",
    "changeLabel": "{from}–{to} vs. 1961–1990",
    "stations": "Weather stations",
    "cities": { "berlin": "Berlin", "newYork": "New York", "tokyo": "Tokyo", "moscow": "Moscow", "adelaide": "Adelaide" }
  },
  "de": {
    "subtitle": "Jahresmitteltemperatur, {first}–{last}",
    "aria": "Wärmestreifen für {city}, {first} bis {last}: {change} in den letzten zehn Jahren gegenüber 1961–1990",
    "explore": "Station ansehen",
    "changeLabel": "{from}–{to} ggü. 1961–1990",
    "stations": "Wetterstationen",
    "cities": { "berlin": "Berlin", "newYork": "New York", "tokyo": "Tokio", "moscow": "Moskau", "adelaide": "Adelaide" }
  },
  "it": {
    "subtitle": "Temperatura media annua, {first}–{last}",
    "aria": "Strisce del riscaldamento per {city}, dal {first} al {last}: {change} negli ultimi dieci anni rispetto al 1961–1990",
    "explore": "Esplora la stazione",
    "changeLabel": "{from}–{to} rispetto al 1961–1990",
    "stations": "Stazioni meteo",
    "cities": { "berlin": "Berlino", "newYork": "New York", "tokyo": "Tokyo", "moscow": "Mosca", "adelaide": "Adelaide" }
  },
  "es": {
    "subtitle": "Temperatura media anual, {first}–{last}",
    "aria": "Franjas del calentamiento de {city}, de {first} a {last}: {change} en los últimos diez años frente a 1961–1990",
    "explore": "Ver la estación",
    "changeLabel": "{from}–{to} frente a 1961–1990",
    "stations": "Estaciones meteorológicas",
    "cities": { "berlin": "Berlín", "newYork": "Nueva York", "tokyo": "Tokio", "moscow": "Moscú", "adelaide": "Adelaida" }
  },
  "nl": {
    "subtitle": "Jaargemiddelde temperatuur, {first}–{last}",
    "aria": "Opwarmingsstrepen voor {city}, {first} tot {last}: {change} in de laatste tien jaar t.o.v. 1961–1990",
    "explore": "Bekijk het station",
    "changeLabel": "{from}–{to} t.o.v. 1961–1990",
    "stations": "Weerstations",
    "cities": { "berlin": "Berlijn", "newYork": "New York", "tokyo": "Tokio", "moscow": "Moskou", "adelaide": "Adelaide" }
  },
  "fr": {
    "subtitle": "Température moyenne annuelle, {first}–{last}",
    "aria": "Bandes du réchauffement pour {city}, de {first} à {last} : {change} sur les dix dernières années par rapport à 1961–1990",
    "explore": "Voir la station",
    "changeLabel": "{from}–{to} par rapport à 1961–1990",
    "stations": "Stations météo",
    "cities": { "berlin": "Berlin", "newYork": "New York", "tokyo": "Tokyo", "moscow": "Moscou", "adelaide": "Adélaïde" }
  },
  "pt": {
    "subtitle": "Temperatura média anual, {first}–{last}",
    "aria": "Faixas do aquecimento de {city}, de {first} a {last}: {change} nos últimos dez anos face a 1961–1990",
    "explore": "Ver a estação",
    "changeLabel": "{from}–{to} vs. 1961–1990",
    "stations": "Estações meteorológicas",
    "cities": { "berlin": "Berlim", "newYork": "Nova Iorque", "tokyo": "Tóquio", "moscow": "Moscovo", "adelaide": "Adelaide" }
  },
  "ru": {
    "subtitle": "Среднегодовая температура, {first}–{last}",
    "aria": "Полосы потепления для {city}, {first}–{last}: {change} за последние десять лет по сравнению с 1961–1990",
    "explore": "Открыть станцию",
    "changeLabel": "{from}–{to} к 1961–1990",
    "stations": "Метеостанции",
    "cities": { "berlin": "Берлин", "newYork": "Нью-Йорк", "tokyo": "Токио", "moscow": "Москва", "adelaide": "Аделаида" }
  }
}
</i18n>
