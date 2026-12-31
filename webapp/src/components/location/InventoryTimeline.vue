<template>
  <div class="timeline">
    <ul>
      <li v-for="row in parameters" :key="row.parameter" :title="row.details">
        <span class="timeline-name">{{ row.name }}</span>
        <span class="timeline-years">{{ row.years }}</span>
        <span class="timeline-track" aria-hidden="true">
          <i v-for="tick in ticks" :key="tick.year" class="timeline-grid" :style="{ left: tick.left }" />
          <i v-for="(bar, i) in row.measured" :key="i" class="timeline-bar" :style="bar" />
          <i v-for="(bar, i) in row.model" :key="`model-${i}`" class="timeline-bar model" :style="bar" />
        </span>
      </li>
      <li class="timeline-axis" aria-hidden="true">
        <span class="timeline-track">
          <span v-for="tick in ticks" :key="tick.year" :class="{ start: tick.start }" :style="{ left: tick.left }">{{
            tick.year
          }}</span>
        </span>
      </li>
    </ul>
    <p class="timeline-legend">
      <span v-if="parameters.some((row) => row.measured.length)"><i />{{ t('about.measurements') }}</span>
      <span v-if="parameters.some((row) => row.model.length)"><i class="model" />{{ t('about.models') }}</span>
    </p>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import rawProviders from '~/data/providers.json';
import { coverage, dayNumber, granularityOf, isModel, type InventoryRow } from '~/utils/inventory';
import { useFormat } from './format';
import { compareParameters, useParameterName } from './parameters';

/** One bar per parameter from the first to the last value, paler where data are missing */
const props = defineProps<{
  /** Rows of one granularity */
  rows: InventoryRow[];
  /** First day of the axis; it ends today */
  start: string;
}>();
const { t } = useI18n();
const format = useFormat();
const parameterName = useParameterName();

const today = dayNumber(new Date().toISOString().slice(0, 10)) + 1;
/** At least a year, starting on January 1 */
const first = computed(() => dayNumber(`${Math.min(+props.start.slice(0, 4), new Date().getUTCFullYear())}-01-01`));
const position = (day: number) => (Math.min(day, today) - first.value) / (today - first.value);
const percent = (share: number) => `${(share * 100).toFixed(3)}%`;

const ticks = computed(() => {
  const [from, to] = [Number(props.start.slice(0, 4)), new Date().getUTCFullYear()];
  const step = [1, 2, 5, 10, 20, 50].find((s) => (to - from) / s <= 7) ?? 100;
  const years: number[] = [];
  for (let year = Math.ceil(from / step) * step; year <= to; year += step) years.push(year);
  return years
    .map((year) => ({ year, share: position(dayNumber(`${year}-01-01`)) }))
    .filter(({ share }) => share <= 0.97)
    .map(({ year, share }) => ({ year, left: percent(share), start: share < 0.03 }));
});

const bars = (rows: InventoryRow[]) =>
  coverage(rows)
    .filter(({ from }) => from < today)
    .map(({ from, to, completeness }) => ({
      left: percent(position(from)),
      width: percent(position(to) - position(from)),
      opacity: (0.2 + 0.8 * (Math.min(100, completeness) / 100)).toFixed(2)
    }));

const NAMES = Object.fromEntries((rawProviders as Array<{ id: string; name: string }>).map((p) => [p.id, p.name]));

const parameters = computed(() =>
  [...new Set(props.rows.map((row) => row.parameter))].sort(compareParameters).map((parameter) => {
    const rows = props.rows.filter((row) => row.parameter === parameter);
    const measured = rows.filter((row) => !isModel(row.provider));
    const relevant = measured.length ? measured : rows;
    const start = relevant.reduce((min, row) => (row.start < min ? row.start : min), relevant[0].start).slice(0, 4);
    const end = relevant.reduce((max, row) => (row.end > max ? row.end : max), relevant[0].end).slice(0, 4);
    return {
      parameter,
      name: parameterName(parameter, granularityOf(rows[0].provider)),
      years: start === end ? start : `${start}–${end}`,
      measured: bars(measured),
      model: bars(rows.filter((row) => isModel(row.provider))),
      details: rows
        .map(
          (row) =>
            `${NAMES[row.provider] ?? row.provider}: ${format.day(row.start)} – ${format.day(row.end)} (${format.percent(row.completeness)})`
        )
        .join('\n')
    };
  })
);
</script>

<style lang="scss" scoped>
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

ul {
  margin: 0;
  padding: 0;
  list-style: none;
}

li {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 0.2rem 1rem;
  align-items: center;
  padding: 0.3rem 0;
  font-size: 0.85rem;

  @include media-breakpoint-up(md) {
    grid-template-columns: 11rem minmax(0, 1fr) 6rem;
    padding: 0;
  }
}

.timeline-name {
  color: var(--ms-text);
  font-weight: 500;
}

.timeline-years {
  color: var(--ms-muted);
  font-size: 0.8rem;
  font-variant-numeric: tabular-nums;
  text-align: right;

  @include media-breakpoint-up(md) {
    order: 1;
  }
}

.timeline-track {
  position: relative;
  grid-column: 1 / -1;
  height: 16px;

  @include media-breakpoint-up(md) {
    grid-column: 2;
    height: 30px;
  }
}

.timeline-grid {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 1px;
  background: #e9edf3;
}

.timeline-bar {
  position: absolute;
  top: 2px;
  // Even a single day is visible
  min-width: 2px;
  height: 7px;
  border-radius: 1px;
  background: var(--ms-primary);

  @include media-breakpoint-up(md) {
    top: 7px;
    height: 11px;
  }

  &.model {
    top: 11px;
    height: 3px;
    background: var(--ms-subtle);

    @include media-breakpoint-up(md) {
      top: 20px;
    }
  }
}

.timeline-axis .timeline-track {
  height: 1.4rem;
  color: var(--ms-muted);
  font-size: 0.75rem;

  > span {
    position: absolute;
    top: 0.25rem;
    transform: translateX(-50%);

    // Doesn't stick out at the start
    &.start {
      transform: translateX(-20%);
    }
  }
}

.timeline-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 1.25rem;
  margin: 0.9rem 0 0;
  color: var(--ms-muted);
  font-size: 0.8rem;

  span {
    display: inline-flex;
    gap: 0.45rem;
    align-items: center;
  }

  i {
    width: 16px;
    height: 9px;
    border-radius: 1px;
    background: var(--ms-primary);

    &.model {
      height: 3px;
      background: var(--ms-subtle);
    }
  }
}
</style>

<i18n src="./location.i18n.json" />
