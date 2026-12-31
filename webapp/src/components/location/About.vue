<template>
  <!-- Where it is, and what a station is called elsewhere -->
  <Section id="location" first :title="t('about.location')">
    <div class="about-location">
      <Map class="about-map" :lat="latitude" :lon="longitude" />
      <div>
        <dl class="about-facts">
          <div v-for="fact in facts" :key="fact.label">
            <dt>{{ fact.label }}</dt>
            <dd>
              <a v-if="fact.href" :href="fact.href" target="_blank" rel="noopener">{{ fact.value }}</a>
              <template v-else>{{ fact.value }}</template>
            </dd>
          </div>
        </dl>
        <h3 v-if="station" class="about-subheading">{{ t('about.identifiers') }}</h3>
        <dl v-if="station" class="about-facts about-identifiers">
          <div v-for="{ label, value } in identifiers" :key="label">
            <dt>{{ label }}</dt>
            <dd>
              <code>{{ value }}</code>
            </dd>
          </div>
        </dl>
        <slot />
      </div>
    </div>
  </Section>

  <!-- What is measured, and since when -->
  <Section v-if="station" id="inventory" :title="t('inventory')">
    <template v-if="levels.length > 1" #actions>
      <Pills v-model="level" class="d-none d-md-inline-flex" :options="levelOptions" :label="t('history.resolution')" />
    </template>
    <LoadError v-if="error" @retry="retry" />
    <Skeleton v-else-if="!inventory" :height="420" />
    <p v-else-if="!levels.length" class="chart-note mt-0">{{ t('about.noData') }}</p>
    <template v-else>
      <KpiRow v-if="kpis.length" :items="kpis" class="mb-4" />
      <!-- Three options don't fit next to the title on phones -->
      <Pills
        v-if="levels.length > 1"
        v-model="level"
        class="d-md-none mb-3"
        :options="levelOptions"
        :label="t('history.resolution')"
      />
      <InventoryTimeline :rows="sources.filter((row) => granularityOf(row.provider) === level)" :start="firstDay" />
      <p class="chart-note">{{ t('about.gaps') }} {{ t('about.note') }}</p>
    </template>
  </Section>

  <!-- Every source with its parameters -->
  <Section v-if="providers.length" id="sources" :title="t('about.sources')">
    <details v-for="provider in providers" :key="provider.id" class="about-source">
      <summary>
        <icon :icon="['fas', 'chevron-right']" class="about-source-icon" />
        <span class="about-source-name">
          {{ provider.name }}
          <small>{{ provider.kind }}</small>
        </span>
        <span class="about-source-count">{{ t('about.count', { count: provider.rows.length }) }}</span>
        <span class="about-source-period"
          >{{ date(provider.start, provider.level) }} – {{ date(provider.end, provider.level) }}</span
        >
      </summary>
      <div class="table-responsive">
        <table class="table">
          <thead>
            <tr>
              <th scope="col">{{ t('parameter') }}</th>
              <th scope="col">{{ t('about.from') }}</th>
              <th scope="col">{{ t('about.to') }}</th>
              <th scope="col">{{ t('about.completeness') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in provider.rows" :key="row.parameter">
              <th scope="row">{{ parameterName(row.parameter, provider.level) }}</th>
              <td>{{ date(row.start, provider.level) }}</td>
              <td>{{ date(row.end, provider.level) }}</td>
              <td>{{ format.percent(row.completeness) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </details>
  </Section>

  <Section v-if="nearby.length || nearbyError" id="nearby" :title="t('nearbyStations')">
    <LoadError v-if="nearbyError" @retry="retryNearby" />
    <ul v-else class="about-nearby">
      <li v-for="other in nearby" :key="other.id">
        <router-link :to="$lp(`/station/${other.id}`)">{{ stationLabel(other, format.locale.value) }}</router-link>
        <span>{{ format.distance((other.distance ?? 0) / 1000) }}</span>
      </li>
    </ul>
  </Section>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { useI18n } from 'vue-i18n';
import LoadError from '~/components/alerts/LoadError.vue';
import Section from '~/components/dashboard/Section.vue';
import Map from '~/components/panels/Map.vue';
import rawProviders from '~/data/providers.json';
import { countryName } from '~/utils/countries';
import { granularityOf, isMerged, isModel, observedRange, type Granularity } from '~/utils/inventory';
import { fetchInventory, fetchNearby, stationLabel, type Station } from '~/utils/meteostat';
import { useAsync } from './context';
import { useFormat } from './format';
import InventoryTimeline from './InventoryTimeline.vue';
import { compareParameters, useParameterName } from './parameters';
import KpiRow, { type Kpi } from './KpiRow.vue';
import Pills from './Pills.vue';
import Skeleton from './Skeleton.vue';

/** About a weather station (location, identifiers and inventory) or a place (location) */
const props = defineProps<{
  country: string;
  region: string | null;
  latitude: number;
  longitude: number;
  elevation: number | null;
  timezone: string | null;
  station?: Station;
}>();
const { t } = useI18n();
const format = useFormat();
const parameterName = useParameterName();

/* Meta data ------------------------------------------------------------------ */

const facts = computed(() => {
  const { country, region, elevation, timezone, latitude, longitude } = props;
  return [
    { label: t('country'), value: countryName(country, format.locale.value) },
    { label: t('region'), value: region },
    { label: t('elevation'), value: elevation === null ? null : format.height(elevation) },
    { label: t('timezone'), value: timezone },
    {
      label: t('coordinates'),
      value: `${latitude}, ${longitude}`,
      href: `https://www.google.com/maps/place/${latitude},${longitude}`
    }
  ].filter((fact): fact is { label: string; value: string; href?: string } => Boolean(fact.value));
});

const IDENTIFIERS: Record<string, string> = { ghcn: 'GHCN-D', ghcnh: 'GHCN-H' };
const identifiers = computed(() => {
  if (!props.station) return [];
  const { national, wmo, icao, ...others } = props.station.identifiers as Record<string, string | undefined>;
  return [
    { label: 'Meteostat', value: props.station.id },
    { label: t('national'), value: national },
    { label: 'WMO', value: wmo },
    { label: 'ICAO', value: icao },
    ...Object.entries(others).map(([key, value]) => ({ label: IDENTIFIERS[key] ?? key.toUpperCase(), value }))
  ].filter((identifier) => identifier.value);
});

/* Inventory ------------------------------------------------------------------ */

const { data: inventory, error, retry } = useAsync(() => (props.station ? fetchInventory(props.station.id) : null));

/** What the sources deliver, without the data sets Meteostat makes from it */
const sources = computed(() => (inventory.value ?? []).filter(({ provider }) => !isMerged(provider)));
const measured = computed(() => sources.value.filter(({ provider }) => !isModel(provider)));
const firstDay = computed(() => sources.value.reduce((min, row) => (row.start < min ? row.start : min), '9999'));

const levels = computed(() =>
  (['hourly', 'daily', 'monthly'] as const).filter((key) =>
    sources.value.some(({ provider }) => granularityOf(provider) === key)
  )
);
const chosen = ref<Granularity | null>(null);
const level = computed<Granularity>({
  get: () => (chosen.value && levels.value.includes(chosen.value) ? chosen.value : levels.value[0]),
  set: (value) => (chosen.value = value)
});
const levelOptions = computed(() => levels.value.map((value) => ({ value, label: t(`history.${value}`) })));

const kpis = computed<Kpi[]>(() => {
  const range = observedRange(measured.value);
  if (!range) return [];
  const count = (key: 'provider' | 'parameter') => String(new Set(measured.value.map((row) => row[key])).size);
  return [
    { label: t('about.since'), value: format.day(range.start) },
    { label: t('about.latest'), value: format.day(range.end) },
    { label: t('about.parameters'), value: count('parameter'), minor: true },
    { label: t('about.sources'), value: count('provider'), minor: true }
  ];
});

/** Monthly values belong to the whole month */
const date = (day: string, granularity: Granularity) =>
  granularity === 'monthly' ? format.month(day.slice(0, 7), 'short') : format.day(day);

const NAMES = Object.fromEntries((rawProviders as Array<{ id: string; name: string }>).map((p) => [p.id, p.name]));
/** Measurements first, then those with the longest history */
const providers = computed(() =>
  [...new Set(sources.value.map((row) => row.provider))]
    .map((id) => {
      const rows = sources.value.filter((row) => row.provider === id);
      const granularity = granularityOf(id);
      return {
        id,
        name: NAMES[id] ?? id,
        level: granularity,
        kind: [t(`history.${granularity}`), isModel(id) ? t('about.model') : null].filter(Boolean).join(' · '),
        model: isModel(id),
        start: rows.reduce((min, row) => (row.start < min ? row.start : min), rows[0].start),
        end: rows.reduce((max, row) => (row.end > max ? row.end : max), rows[0].end),
        rows: rows.sort((a, b) => compareParameters(a.parameter, b.parameter))
      };
    })
    .sort((a, b) => Number(a.model) - Number(b.model) || a.start.localeCompare(b.start))
);

/* Nearby stations ------------------------------------------------------------ */

const NEARBY = 10;
const {
  data: around,
  error: nearbyError,
  retry: retryNearby
} = useAsync(() => fetchNearby(props.latitude, props.longitude));
const nearby = computed(() => (around.value ?? []).filter(({ id }) => id !== props.station?.id).slice(0, NEARBY));
</script>

<style lang="scss" scoped>
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

.about-location {
  display: grid;
  gap: 1.25rem;

  @include media-breakpoint-up(lg) {
    grid-template-columns: minmax(0, 3fr) minmax(0, 2fr);
    gap: 3rem;
  }
}

.about-map {
  height: 260px;
  overflow: hidden;
  border-radius: var(--ms-radius);
  // Leaflet panes use z-index up to 1000
  isolation: isolate;

  @include media-breakpoint-up(lg) {
    height: 100%;
    min-height: 420px;
  }
}

.about-facts {
  margin: 0;

  > div {
    display: flex;
    gap: 1rem;
    justify-content: space-between;
    padding: 0.5rem 0;
    border-bottom: 1px solid var(--ms-border);
    font-size: 0.875rem;
  }

  > div:first-child {
    padding-top: 0;
  }

  dt {
    color: var(--ms-muted);
    font-weight: 400;
  }

  dd {
    margin: 0;
    color: var(--ms-ink);
    font-weight: 500;
    text-align: right;
    overflow-wrap: anywhere;
  }

  a {
    color: inherit;

    &:hover {
      color: var(--ms-primary);
    }
  }

  code {
    color: inherit;
    font-family: var(--ms-mono);
    font-size: 0.8rem;
  }
}

.about-identifiers {
  @include media-breakpoint-down(sm) {
    display: grid;
    grid-template-columns: 1fr 1fr;
    column-gap: 1.5rem;

    > div,
    > div:first-child {
      gap: 0.4rem;
      padding: 0.45rem 0;
      font-size: 0.8rem;
    }

    code {
      font-size: 0.75rem;
    }
  }
}

.about-subheading {
  margin: 1.5rem 0 0.75rem;
  color: var(--ms-ink);
  font-size: 0.95rem;
  font-weight: 600;
}

.about-source {
  border-bottom: 1px solid var(--ms-border);

  &:last-child {
    border-bottom: 0;
  }

  summary {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    gap: 0.1rem 0.75rem;
    align-items: baseline;
    padding: 0.7rem 0;
    font-size: 0.875rem;
    list-style: none;
    cursor: pointer;

    &::-webkit-details-marker {
      display: none;
    }

    &:hover .about-source-name {
      color: var(--ms-primary);
    }

    @include media-breakpoint-up(md) {
      grid-template-columns: auto minmax(0, 1fr) 8rem 15rem;
    }
  }

  .table {
    margin: 0 0 1rem;
    font-size: 0.85rem;
    font-variant-numeric: tabular-nums;

    th,
    td {
      padding: 0.4rem 0.75rem 0.4rem 0;
      white-space: nowrap;
    }

    th {
      color: var(--ms-text);
      font-weight: 500;
    }

    thead th {
      color: var(--ms-muted);
      font-size: 0.8rem;
    }

    tbody tr:last-child > * {
      border-bottom: 0;
    }

    @include media-breakpoint-up(md) {
      width: calc(100% - 1.4rem);
      margin-left: 1.4rem;
    }
  }
}

.about-source-icon {
  width: 0.65rem;
  color: var(--ms-subtle);
  font-size: 0.7rem;
  transition: transform 0.15s;

  [open] > summary > & {
    transform: rotate(90deg);
  }
}

.about-source-name {
  color: var(--ms-ink);
  font-weight: 600;

  small {
    margin-left: 0.4rem;
    color: var(--ms-muted);
    font-size: 0.8rem;
    font-weight: 400;
  }
}

.about-source-count,
.about-source-period {
  color: var(--ms-muted);
  font-size: 0.8rem;

  @include media-breakpoint-down(md) {
    grid-column: 2;
  }
}

.about-source-count {
  @include media-breakpoint-down(md) {
    display: none;
  }
}

.about-source-period {
  font-variant-numeric: tabular-nums;

  @include media-breakpoint-up(md) {
    text-align: right;
  }
}

.about-nearby {
  margin: 0;
  padding: 0;
  list-style: none;

  @include media-breakpoint-up(md) {
    columns: 2;
    column-gap: 3rem;
  }

  li {
    display: flex;
    gap: 1rem;
    justify-content: space-between;
    padding: 0.5rem 0;
    border-bottom: 1px solid var(--ms-border);
    font-size: 0.875rem;
    break-inside: avoid;
  }

  span {
    flex-shrink: 0;
    color: var(--ms-muted);
  }
}
</style>

<i18n src="./location.i18n.json" />
<i18n src="../panels/Meta.i18n.json" />
