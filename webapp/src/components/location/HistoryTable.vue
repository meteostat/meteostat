<template>
  <div>
    <div ref="scroller" class="history-table">
      <table class="table table-hover align-middle mb-0">
        <thead>
          <tr>
            <th scope="col" class="time" :aria-sort="ariaSort('time')">
              <button type="button" @click="sortBy('time')">{{ timeTitle }} <SortIcon column="time" /></button>
            </th>
            <th v-if="conditions" scope="col" class="condition">
              <span class="visually-hidden">{{ t('$meteo.weather') }}</span>
            </th>
            <th v-for="column in columns" :key="column.key" scope="col" :aria-sort="ariaSort(column.key)">
              <button type="button" @click="sortBy(column.key)">
                <SortIcon :column="column.key" /> {{ column.label }} <small v-if="column.unit">{{ column.unit }}</small>
              </button>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, i) in visible" :key="`${row.time}-${i}`">
            <th scope="row" class="time">{{ timeLabel(row.time) }}</th>
            <td v-if="conditions" class="condition" v-bind="sourceOf(row, ['coco'])">
              <i
                v-if="commonCondition([row.coco ?? null])"
                :class="`wi wi-${conditionIcon(row.coco)}`"
                :style="{ color: conditionGroup(row.coco!)?.color }"
                role="img"
                :aria-label="t(`conditions.${row.coco}`)"
                :title="t(`conditions.${row.coco}`)"
              />
            </td>
            <template v-for="column in columns" :key="column.key">
              <td v-if="row[column.key] == null" class="missing">–</td>
              <td v-else v-bind="sourceOf(row, column.key === 'wspd' ? ['wspd', 'wdir'] : [column.key])">
                <span
                  v-if="column.key === 'wspd' && row.wdir != null && row.wspd"
                  class="wind"
                  :style="{ transform: `rotate(${row.wdir + 180}deg)` }"
                  role="img"
                  :aria-label="`${t('$params.wdir')}: ${row.wdir}°`"
                  :title="`${t('$params.wdir')}: ${row.wdir}°`"
                  >↑</span
                >
                {{ format.number(row[column.key]! * (column.factor ?? 1), column.digits) }}
              </td>
            </template>
          </tr>
        </tbody>
      </table>
      <!-- Reaching this shows the next rows -->
      <div ref="end" aria-hidden="true" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, h, onBeforeUnmount, onMounted, reactive, ref, resolveComponent, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import { commonCondition, conditionGroup, conditionIcon } from '~/utils/conditions';
import { providersOf } from '~/utils/inventory';
import type { Parameter, Row } from '~/utils/meteostat';
import { MODEL_COLOR } from './chart';
import { useFormat } from './format';

export interface TableColumn {
  key: Parameter;
  label: string;
  /** Left out if it's the same as before */
  unit?: string;
  digits: number;
  /** Converts the value to the unit */
  factor?: number;
}

/** Rows of the history: sortable, more rows are shown while scrolling */
const props = defineProps<{
  rows: Row[];
  columns: TableColumn[];
  /** Column with weather icons */
  conditions: boolean;
  timeTitle: string;
  timeLabel: (time: string) => string;
  /** Names the providers of a value */
  sourceText: (providers: string[]) => string;
  /** Whether values are marked as model data */
  highlighted: (row: Row, keys: Parameter[]) => boolean;
}>();
const { t } = useI18n();
const format = useFormat();

/** Values with model data are highlighted like in the charts */
function sourceOf(row: Row, keys: Parameter[]) {
  const providers = providersOf(keys.map((key) => (row[key] == null ? null : row.sources?.[key])));
  if (!providers.length) return {};
  return {
    title: props.sourceText(providers),
    style: props.highlighted(row, keys) ? { backgroundColor: MODEL_COLOR } : undefined
  };
}

const STEP = 60;
type SortKey = 'time' | Parameter;
const count = ref(STEP);
const sort = reactive<{ key: SortKey; ascending: boolean }>({ key: 'time', ascending: true });
function sortBy(key: SortKey) {
  // Highest values first, dates from the start
  sort.ascending = sort.key === key ? !sort.ascending : key === 'time';
  sort.key = key;
}
const ariaSort = (key: SortKey) => (sort.key === key ? (sort.ascending ? 'ascending' : 'descending') : undefined);
const SortIcon = ({ column }: { column: SortKey }) =>
  sort.key === column
    ? h(resolveComponent('icon'), { icon: ['fas', sort.ascending ? 'arrow-up' : 'arrow-down'], class: 'sort' })
    : null;
SortIcon.props = ['column'];
watch(
  () => [props.rows, sort.key, sort.ascending],
  () => {
    count.value = STEP;
    scroller.value?.scrollTo({ top: 0 });
  }
);

const sorted = computed(() => {
  const { key, ascending } = sort;
  const direction = ascending ? 1 : -1;
  return [...props.rows].sort((a, b) => {
    if (key === 'time') return a.time.localeCompare(b.time) * direction;
    const [x, y] = [a[key], b[key]];
    // Missing values are last in both directions
    if (x == null || y == null) return Number(x == null) - Number(y == null);
    return (x - y) * direction;
  });
});
const visible = computed(() => sorted.value.slice(0, count.value));

const scroller = ref<HTMLElement>();
const end = ref<HTMLElement>();
let observer: IntersectionObserver | null = null;
onMounted(() => {
  observer = new IntersectionObserver(
    ([entry]) => {
      if (!entry?.isIntersecting || count.value >= props.rows.length) return;
      count.value += STEP;
      // Still in view after rendering? Observing again reports it once more
      observer?.unobserve(end.value!);
      requestAnimationFrame(() => end.value && observer?.observe(end.value));
    },
    { root: scroller.value, rootMargin: '0px 0px 400px 0px' }
  );
  observer.observe(end.value!);
});
onBeforeUnmount(() => observer?.disconnect());
</script>

<style lang="scss" scoped>
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';

/* Scrolls by itself; the headings and the time stay visible */
.history-table {
  overflow: auto;
  max-height: 70vh;
  border: 1px solid var(--ms-border);
  border-radius: 12px;
  background: #fff;
}

table {
  --bs-table-hover-bg: var(--ms-surface);

  border-collapse: separate;
  border-spacing: 0;
  font-variant-numeric: tabular-nums;
}

th,
td {
  padding: 0.5rem 0.6rem;
  border-color: var(--ms-border);
  color: var(--ms-text);
  font-size: 0.85rem;
  text-align: right;
  white-space: nowrap;
}

/* Headings */
thead {
  position: sticky;
  top: 0;
  z-index: 2;

  th {
    padding: 0;
    background: var(--ms-surface);
    color: var(--ms-ink);
    font-size: 0.8rem;
    font-weight: 600;
    line-height: 1.25rem;
    vertical-align: bottom;
  }

  button {
    display: block;
    width: 100%;
    padding: 0.6rem 0.6rem;
    border: 0;
    background: none;
    color: inherit;
    font-weight: inherit;
    line-height: inherit;
    text-align: inherit;

    &:hover {
      color: $primary;
    }
  }

  small {
    color: var(--ms-muted);
    font-size: 0.75rem;
    font-weight: 400;
  }

  .sort {
    color: $primary;
    font-size: 0.65rem;
  }
}

/* Time */
.time {
  position: sticky;
  left: 0;
  z-index: 1;
  text-align: left;
}

tbody .time {
  background: #fff;
  color: var(--ms-ink);
  font-weight: 500;
}

tbody tr:hover .time {
  background: var(--ms-surface);
}

tbody tr:last-child > * {
  border-bottom: 0;
}

.condition {
  padding-right: 0.25rem;
  padding-left: 0.25rem;
  text-align: center;

  i {
    font-size: 1.15rem;
  }
}

.missing {
  color: var(--ms-subtle);
}

.wind {
  display: inline-block;
  margin-right: 0.15rem;
  color: var(--ms-muted);
}
</style>

<style>
@import '~/style/weather-icons/css/weather-icons-meteostat.css';
</style>

<i18n src="../../i18n/conditions.json" />
