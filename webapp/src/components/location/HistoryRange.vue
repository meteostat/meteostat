<template>
  <div ref="root" class="range" @keydown.esc="close(true)">
    <button
      ref="toggle"
      type="button"
      class="range-field"
      aria-haspopup="dialog"
      :aria-expanded="open"
      :aria-label="`${t('history.range')}: ${label}`"
      @click="open = !open"
    >
      <icon :icon="['fas', 'calendar-days']" class="range-icon" />
      <span class="range-label">{{ label }}</span>
      <icon :icon="['fas', 'chevron-down']" class="range-chevron" :class="{ open }" />
    </button>
    <button
      type="button"
      class="range-step"
      :aria-label="t('history.previous')"
      :title="t('history.previous')"
      @click="$emit('change', shiftRange(range, -1, resolution))"
    >
      <icon :icon="['fas', 'chevron-left']" />
    </button>
    <button
      type="button"
      class="range-step"
      :aria-label="t('history.next')"
      :title="t('history.next')"
      :disabled="!next"
      @click="next && $emit('change', next)"
    >
      <icon :icon="['fas', 'chevron-right']" />
    </button>

    <div v-if="open" class="range-popover" role="dialog" :aria-label="t('history.range')">
      <!-- Instead of the arrows next to the field -->
      <div class="range-steps">
        <button type="button" @click="$emit('change', shiftRange(range, -1, resolution))">
          <icon :icon="['fas', 'chevron-left']" /> {{ t('history.previous') }}
        </button>
        <button type="button" :disabled="!next" @click="next && $emit('change', next)">
          {{ t('history.next') }} <icon :icon="['fas', 'chevron-right']" />
        </button>
      </div>
      <!-- Common periods for this resolution -->
      <div class="range-presets">
        <button
          v-for="preset in presets"
          :key="preset.label"
          type="button"
          :class="{ active: sameRange(preset, range) }"
          @click="choose(preset)"
        >
          {{ preset.label }}
        </button>
      </div>

      <form class="range-custom" @submit.prevent="typed && choose(typed)">
        <div class="range-inputs">
          <div v-for="side in sides" :key="side.label" role="group" :aria-label="side.label">
            <span>{{ side.label }}</span>
            <input
              v-if="byDay"
              v-model="side.model.value"
              type="date"
              class="form-control"
              :aria-label="side.label"
              :max="isoDate(maxDate)"
              required
            />
            <div v-else class="range-selects">
              <select
                v-if="resolution === 'monthly'"
                v-model="side.month.value"
                class="form-select"
                :aria-label="`${side.label}: ${t('history.monthly')}`"
              >
                <option v-for="(name, i) in monthNames" :key="i" :value="i">{{ name }}</option>
              </select>
              <select
                v-model="side.year.value"
                class="form-select"
                :aria-label="`${side.label}: ${t('history.annual')}`"
              >
                <option v-for="year in years" :key="year" :value="year">{{ year }}</option>
              </select>
            </div>
          </div>
        </div>
        <DatePicker
          v-if="byDay && !phone"
          :model-value="range"
          is-range
          class="range-calendar"
          :locale="locale"
          color="blue"
          expanded
          borderless
          :max-date="maxDate"
          @update:model-value="pick"
        />
        <div class="range-footer">
          <small v-if="available">
            {{ t('history.available', { start: day(available.start), end: day(available.end) }) }}
          </small>
          <button type="submit" class="btn btn-primary btn-sm" :disabled="!typed || sameRange(typed, range)">
            {{ t('history.apply') }}
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, defineAsyncComponent, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import {
  addDays,
  endOfMonth,
  endOfYear,
  getYear,
  parseISO,
  startOfMonth,
  startOfYear,
  subDays,
  subMonths,
  subYears
} from 'date-fns';
import type { DataRange } from '~/utils/inventory';
import { usePhone } from '~/utils/phone';
import { useFormat } from './format';
import {
  FORECAST_DAYS,
  isAllowed,
  isoDate,
  nextRange,
  parseRange,
  rangeLabel,
  sameRange,
  shiftRange,
  type DateRange,
  type Resolution
} from './history';

/** Not needed on phones and until the field is opened */
const DatePicker = defineAsyncComponent(async () => (await import('~/components/calendar')).DatePicker);

/** Period of the history: a field which opens common periods and exact dates, and steps to the next period */
const props = defineProps<{
  range: DateRange;
  resolution: Resolution;
  available: DataRange | null;
  /** The default period: the last days, months or years with data */
  latest: DateRange;
}>();
const emit = defineEmits<{ change: [range: DateRange] }>();
const { t } = useI18n();
const { locale, day } = useFormat();

const today = new Date();
/** Forecasts are available for some days */
const maxDate = addDays(today, FORECAST_DAYS);
const next = computed(() => nextRange(props.range, props.resolution, today));
const byDay = computed(() => props.resolution === 'hourly' || props.resolution === 'daily');

const phone = usePhone();
const label = computed(() => rangeLabel(props.range, props.resolution, locale.value, phone.value));

/* Popover ----------------------------------------------------------------------- */

const root = ref<HTMLElement>();
const toggle = ref<HTMLElement>();
const open = ref(false);
function close(focus = false) {
  if (open.value && focus) toggle.value?.focus();
  open.value = false;
}
const outside = (event: PointerEvent) => {
  if (!root.value?.contains(event.target as Node)) close();
};
onMounted(() => document.addEventListener('pointerdown', outside));
onBeforeUnmount(() => document.removeEventListener('pointerdown', outside));

function choose({ start, end }: DateRange) {
  emit('change', { start, end });
  close(true);
}
const pick = (range: DateRange | null) => range?.start && range.end && choose(range);

/* Exact dates ---------------------------------------------------------------------- */

const input = () => ({ model: ref(''), month: ref(0), year: ref(0) });
const [from, to] = [input(), input()];
const sides = computed(() => [
  { label: t('history.from'), ...from },
  { label: t('history.to'), ...to }
]);
watch(
  [() => props.range, () => props.resolution, open],
  () => {
    const { start, end } = props.range;
    for (const [side, date] of [
      [from, start],
      [to, end]
    ] as const) {
      side.model.value = isoDate(date);
      side.month.value = date.getMonth();
      side.year.value = Math.min(date.getFullYear(), years.value[0]);
    }
  },
  { flush: 'post' }
);
const typed = computed<DateRange | null>(() => {
  if (byDay.value) return parseRange(`${from.model.value}/${to.model.value}`);
  const annual = props.resolution === 'annual';
  const first = new Date(from.year.value, annual ? 0 : from.month.value, 1);
  const last = new Date(to.year.value, annual ? 11 : to.month.value, 1);
  if (first > last) return null;
  const range = { start: first, end: endOfMonth(last) };
  // Too few months or years for a chart
  return isAllowed(props.resolution, range) ? range : null;
});

const years = computed(() => {
  // Annual values only exist for years which are over
  const last = getYear(today) - (props.resolution === 'annual' ? 1 : 0);
  const first = Math.min(props.available ? getYear(parseISO(props.available.start)) : 1940, getYear(props.range.start));
  return Array.from({ length: Math.max(1, last - first + 1) }, (_, i) => last - i);
});
const monthNames = computed(() =>
  Array.from({ length: 12 }, (_, i) =>
    new Intl.DateTimeFormat(locale.value, { month: 'short' }).format(new Date(2026, i, 1))
  )
);

/* Common periods --------------------------------------------------------------------- */

const presets = computed(() => {
  const item = (label: string, start: Date, end: Date) => ({ label, start, end });
  const days = (n: number) => item(t('history.lastDays', { n }), subDays(today, n), subDays(today, 1));
  const months = (n: number) =>
    item(t('history.lastMonths', { n }), startOfMonth(subMonths(today, n)), endOfMonth(subMonths(today, 1)));
  const lastYear = subYears(today, 1);
  const lastYears = (n: number) =>
    item(t('history.lastYears', { n }), startOfYear(subYears(today, n)), endOfYear(lastYear));
  const month = subMonths(today, 1);
  const calendarYears = [
    item(t('history.thisYear'), startOfYear(today), today),
    item(String(getYear(lastYear)), startOfYear(lastYear), endOfYear(lastYear))
  ];
  const all = props.available
    ? [item(t('history.all'), parseISO(props.available.start), parseISO(props.available.end))]
    : [];
  const options = {
    hourly: [
      item(t('history.today'), today, today),
      item(t('history.yesterday'), subDays(today, 1), subDays(today, 1)),
      days(3),
      days(7),
      days(14),
      days(30)
    ],
    daily: [
      days(30),
      days(90),
      days(365),
      item(t('history.lastMonth'), startOfMonth(month), endOfMonth(month)),
      ...calendarYears,
      lastYears(3),
      ...all
    ],
    monthly: [months(12), months(36), ...calendarYears, lastYears(5), lastYears(10), lastYears(30), ...all],
    annual: [lastYears(10), lastYears(30), lastYears(50), ...all]
  }[props.resolution];
  // Closed stations: no common period has data
  const latest = options.some((option) => sameRange(option, props.latest))
    ? []
    : [{ label: t('history.latest'), ...props.latest }];
  return [...latest, ...options].filter((option) => isAllowed(props.resolution, option));
});
</script>

<style lang="scss">
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';
@import '~/style/calendar.scss';

.range {
  position: relative;
  display: flex;
  gap: 0.15rem;
  align-items: center;

  // The popover starts at the left edge of the toolbar, where there's enough room for it
  @include media-breakpoint-down(lg) {
    position: static;
  }

  @include media-breakpoint-down(md) {
    flex: 1 1 0;
    min-width: 0;
  }
}

.range-field {
  display: inline-flex;
  flex: 1 1 auto;
  gap: 0.6rem;
  align-items: center;
  height: 38px;
  margin-right: 0.25rem;
  // The arrows stay in place while stepping through periods
  min-width: 235px;
  padding: 0 0.8rem;
  border: 1px solid var(--ms-border-strong);
  border-radius: 9px;
  background: #fff;
  color: var(--ms-ink);
  font-size: 0.875rem;
  font-weight: 500;
  transition:
    border-color 0.15s,
    box-shadow 0.15s;

  @include media-breakpoint-down(lg) {
    margin-right: 0;
  }

  @include media-breakpoint-down(md) {
    min-width: 0;
    padding: 0 0.7rem;
    font-size: 0.8125rem;

    // The date needs the space on phones
    .range-icon,
    .range-chevron {
      display: none;
    }
  }

  &:hover {
    border-color: var(--ms-subtle);
  }

  &:focus-visible,
  &[aria-expanded='true'] {
    border-color: $primary;
    outline: 0;
    box-shadow: 0 0 0 3px rgba(var(--ms-primary-rgb), 0.15);
  }
}

.range-label {
  overflow: hidden;
  font-variant-numeric: tabular-nums;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.range-icon {
  color: var(--ms-muted);
}

.range-chevron {
  margin-left: auto;
  color: var(--ms-subtle);
  font-size: 0.65rem;
  transition: transform 0.15s;

  &.open {
    transform: rotate(180deg);
  }
}

.range-steps {
  display: none;
  justify-content: space-between;
  padding: 0.5rem 0.75rem 0;

  button {
    padding: 0.35rem 0;
    border: 0;
    background: none;
    color: $primary;
    font-size: 0.8rem;
    font-weight: 500;

    &:disabled {
      opacity: 0.35;
    }
  }

  svg {
    margin: 0 0.15rem;
    font-size: 0.65rem;
  }
}

.range-step {
  flex-shrink: 0;
  width: 34px;
  height: 38px;
  border: 0;
  border-radius: 9px;
  background: transparent;
  color: var(--ms-muted);
  font-size: 0.8rem;
  transition:
    background 0.15s,
    color 0.15s;

  &:hover:not(:disabled) {
    background: var(--ms-surface-2);
    color: var(--ms-ink);
  }

  &:disabled {
    opacity: 0.35;
  }

  @include media-breakpoint-down(lg) {
    display: none;
  }
}

.range-popover {
  position: absolute;
  z-index: 20;
  top: calc(100% + 8px);
  left: 0;
  display: flex;
  width: 540px;
  border: 1px solid var(--ms-border);
  border-radius: 14px;
  background: #fff;
  box-shadow: 0 18px 48px -12px rgb(15 27 45 / 25%);

  @include media-breakpoint-down(lg) {
    flex-wrap: wrap;

    .range-steps {
      display: flex;
      flex: 0 0 100%;
    }
  }

  @include media-breakpoint-down(sm) {
    flex-flow: column nowrap;
    width: 100%;

    .range-steps {
      flex: none;
    }
  }
}

.range-presets {
  display: flex;
  flex: 0 0 170px;
  flex-direction: column;
  gap: 2px;
  padding: 0.75rem;
  border-right: 1px solid var(--ms-border);

  button {
    padding: 0.45rem 0.7rem;
    border: 0;
    border-radius: 8px;
    background: transparent;
    color: var(--ms-text);
    font-size: 0.85rem;
    line-height: 1.3;
    text-align: left;

    &:hover {
      background: var(--ms-surface-2);
      color: var(--ms-ink);
    }

    &.active {
      background: rgba(var(--ms-primary-rgb), 0.1);
      color: $primary;
      font-weight: 600;
    }
  }

  @include media-breakpoint-down(sm) {
    flex: none;
    flex-flow: row wrap;
    border-right: 0;
    border-bottom: 1px solid var(--ms-border);

    button {
      background: var(--ms-surface);
    }
  }
}

.range-custom {
  display: flex;
  flex: 1 1 0;
  flex-direction: column;
  gap: 0.75rem;
  min-width: 0;
  padding: 1rem;
}

.range-inputs {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;

  > div {
    min-width: 0;
  }

  span {
    display: block;
    margin-bottom: 0.25rem;
    color: var(--ms-muted);
    font-size: 0.8rem;
    font-weight: 500;
  }

  // The calendar is right below
  @include media-breakpoint-up(sm) {
    input::-webkit-calendar-picker-indicator {
      display: none;
    }
  }

  .form-control,
  .form-select {
    min-width: 0;
    font-size: 0.85rem;
  }
}

.range-selects {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.range-footer {
  display: flex;
  gap: 1rem;
  align-items: center;
  margin-top: auto;

  small {
    color: var(--ms-muted);
    font-size: 0.75rem;
    line-height: 1.4;
  }

  .btn {
    flex-shrink: 0;
    margin-left: auto;
  }
}

// v-calendar, themed like the other date pickers (style/calendar.scss)
.range-calendar.vc-container,
.range-calendar .vc-blue {
  @include calendar-theme;
}

.range-calendar.vc-container {
  @include calendar-layout;

  .vc-title,
  .vc-arrow {
    background: transparent;

    &:hover {
      background: var(--ms-surface-2);
    }
  }
}
</style>

<i18n src="./location.i18n.json" />
