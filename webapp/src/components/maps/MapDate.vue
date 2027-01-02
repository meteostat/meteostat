<template>
  <div
    class="map-date"
    :class="{ 'map-date-compact': compact }"
  >
    <button
      v-if="!compact"
      type="button"
      class="map-date-step"
      :title="labels.previous"
      :aria-label="labels.previous"
      :disabled="modelValue <= min"
      @click="step(-1)"
    >
      <icon :icon="['fas', 'chevron-left']" />
    </button>
    <!--
      Same calendar as the dashboards (v-calendar), above the button (compact: right-aligned to
      it, as it's on the right of the screen). Months: a month picker that opens the same way.
    -->
    <component
      :is="unit === 'month' ? 'MapMonthPicker' : 'DatePicker'"
      v-bind="pickerProps"
      @update:model-value="onPick"
    >
      <template #default="{ togglePopover }">
        <button
          v-if="compact"
          type="button"
          class="map-date-field"
          aria-haspopup="dialog"
          :aria-label="`${labels.date}: ${label || display}`"
          @click="togglePopover({ target: $event.currentTarget })"
        >
          <span>{{ label || displayShort }}</span>
        </button>
        <button
          v-else
          type="button"
          class="map-date-field"
          aria-haspopup="dialog"
          :aria-label="`${labels.date}: ${display}`"
          @click="togglePopover()"
        >
          <small>{{ labels.date }}</small>
          <span class="map-date-long">{{ display }}</span>
          <span class="map-date-short">{{ displayShort }}</span>
        </button>
      </template>
    </component>
    <button
      v-if="!compact"
      type="button"
      class="map-date-step"
      :title="labels.next"
      :aria-label="labels.next"
      :disabled="modelValue >= max"
      @click="step(1)"
    >
      <icon :icon="['fas', 'chevron-right']" />
    </button>
  </div>
</template>

<script lang="ts">
import { defineComponent, type PropType } from 'vue';
import { DatePicker } from '~/components/calendar';
import { formatDate, parseDate, shiftDate } from './hourly';
import { shiftMonth } from './monthly';
import MapMonthPicker from './MapMonthPicker.vue';

export interface MapDateLabels {
  date: string;
  previous: string;
  next: string;
  /** Month picker (unit="month") */
  previousYear?: string;
  nextYear?: string;
}

const toDate = (value: string): Date => new Date(parseDate(value) ?? Date.now());

/**
 * Day selection (v-model: YYYY-MM-DD), styled like the map pickers. `compact`: only a button
 * that opens the calendar, showing `label` (e.g. the selected time), for the timeline on phones.
 * unit="month": month selection (v-model: its first day, YYYY-MM-01) with a month picker.
 */
export default defineComponent({
  name: 'MapDate',

  components: { DatePicker, MapMonthPicker },

  props: {
    modelValue: {
      type: String,
      required: true
    },
    min: {
      type: String,
      required: true
    },
    max: {
      type: String,
      required: true
    },
    locale: {
      type: String,
      default: 'en'
    },
    labels: {
      type: Object as PropType<MapDateLabels>,
      required: true
    },
    /** Only the button that opens the calendar, without a box and the previous / next buttons */
    compact: {
      type: Boolean,
      default: false
    },
    /** Text of the compact button (default: the short date) */
    label: {
      type: String,
      default: ''
    },
    /** Select days or months */
    unit: {
      type: String as PropType<'day' | 'month'>,
      default: 'day'
    }
  },

  emits: ['update:modelValue'],

  computed: {
    selectedDate(): Date {
      return toDate(this.modelValue);
    },

    minDate(): Date {
      return toDate(this.min);
    },

    maxDate(): Date {
      return toDate(this.max);
    },

    /** Props of the day calendar (v-calendar) or the month picker */
    pickerProps(): Record<string, unknown> {
      const placement = this.compact ? 'top-end' : 'top-start';
      const common = { modelValue: this.selectedDate, minDate: this.minDate, maxDate: this.maxDate, locale: this.locale };
      if (this.unit === 'month') {
        const labels = { previousYear: this.labels.previousYear ?? '', nextYear: this.labels.nextYear ?? '' };
        return { ...common, labels, placement };
      }
      return {
        ...common,
        attributes: this.attributes,
        popover: { visibility: 'click', placement },
        color: 'blue',
        class: 'map-date-calendar'
      };
    },

    /** Today highlighted, as on the dashboards */
    attributes() {
      return [{ key: 'today', highlight: { color: 'blue', fillMode: 'light' }, dates: new Date() }];
    },

    /** Small screens, e.g. "Dec 5" (with the year if it isn't the current one) or "Dec 2026" */
    displayShort(): string {
      if (this.unit === 'month') {
        return this.selectedDate.toLocaleDateString(this.locale, { month: 'short', year: 'numeric' });
      }
      const thisYear = this.selectedDate.getFullYear() === new Date().getFullYear();
      return this.selectedDate.toLocaleDateString(this.locale, {
        day: 'numeric',
        month: 'short',
        year: thisYear ? undefined : 'numeric'
      });
    },

    /** e.g. "Sat, Dec 5, 2026" or "December 2026" */
    display(): string {
      if (this.unit === 'month') {
        return this.selectedDate.toLocaleDateString(this.locale, { month: 'long', year: 'numeric' });
      }
      return this.selectedDate.toLocaleDateString(this.locale, {
        weekday: 'short',
        day: 'numeric',
        month: 'short',
        year: 'numeric'
      });
    }
  },

  methods: {
    select(value: string) {
      // YYYY-MM-DD compares like a date
      if (parseDate(value) === null || value < this.min || value > this.max || value === this.modelValue) return;
      this.$emit('update:modelValue', value);
    },

    step(count: number) {
      this.select(this.unit === 'month' ? shiftMonth(this.modelValue, count) : shiftDate(this.modelValue, count));
    },

    onPick(date: Date | null) {
      if (!date) return;
      const value = formatDate(date.getTime());
      this.select(this.unit === 'month' ? `${value.slice(0, 7)}-01` : value);
    }
  }
});
</script>

<style lang="scss" scoped>
.map-date {
  display: flex;
  align-items: center;
  gap: 0.2rem;
  max-width: 100%;
  height: 48px;
  padding: 0 0.3rem;
  border: 1px solid var(--ms-border);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.96);
  box-shadow: var(--ms-shadow);
  color: var(--ms-ink);
}

.map-date-step {
  display: grid;
  flex-shrink: 0;
  place-items: center;
  width: 36px;
  height: 36px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: var(--ms-surface-2);
  color: var(--ms-muted);
  font-size: 0.8rem;

  &:hover:not(:disabled) {
    background: var(--ms-ink);
    color: #fff;
  }

  &:disabled {
    background: transparent;
    color: var(--ms-border-strong);
  }

  &:focus-visible {
    outline: 2px solid var(--ms-primary);
    outline-offset: 1px;
  }
}

.map-date-field {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  min-width: 0;
  padding: 0.15rem 0.4rem;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--ms-ink);
  line-height: 1.15;
  text-align: left;
  white-space: nowrap;

  &:hover {
    background: var(--ms-surface-2);
  }

  &:focus-visible {
    outline: 2px solid var(--ms-primary);
    outline-offset: 1px;
  }

  small {
    color: var(--ms-subtle);
    font-size: 0.65rem;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
  }

  span {
    font-size: 0.9rem;
    font-variant-numeric: tabular-nums;
    font-weight: 600;
  }
}

.map-date-short {
  display: none;
}

/* Small screens: compact, like the map pickers */
@media (max-width: 767.98px) {
  .map-date {
    gap: 0.1rem;
    height: 40px;
    padding: 0 0.25rem;
  }

  .map-date-step {
    width: 30px;
    height: 30px;
    font-size: 0.7rem;
  }

  .map-date-field {
    padding: 0.15rem 0.3rem;

    small,
    .map-date-long {
      display: none;
    }

    .map-date-short {
      display: inline;
      font-size: 0.85rem;
    }
  }
}
</style>

<style lang="scss" scoped>
/* Compact: a plain button inside another control (the timeline on phones) */
.map-date.map-date-compact {
  height: auto;
  padding: 0;
  border: 0;
  background: transparent;
  box-shadow: none;

  .map-date-field {
    flex-direction: row;
    align-items: center;
    padding: 0.3rem 0.45rem;

    span {
      display: inline;
      font-size: 0.85rem;
    }
  }
}
</style>

<style lang="scss">
@import 'bootstrap/scss/functions';
@import '~/style/variables';
@import 'bootstrap/scss/variables';
@import '~/style/calendar.scss';

/* The popover calendar is rendered by v-calendar: global, prefixed styles */
.map-date-calendar.vc-container,
.map-date-calendar .vc-blue {
  @include calendar-theme;
}

.map-date-calendar.vc-container {
  @include calendar-layout;

  padding: 0.5rem 0.25rem 0.6rem;
  /* The popover around it draws the frame: no second border */
  border: 0;
  border-radius: 11px;
}

/* The popover's frame (v-calendar's .vc-popover-content), so the caret matches it */
.vc-popover-content:has(.map-date-calendar) {
  padding: 0;
  border-color: var(--ms-border);
  border-radius: 12px;
  box-shadow:
    0 12px 32px -8px rgba(15, 27, 45, 0.22),
    0 4px 8px -4px rgba(15, 27, 45, 0.08);
}
</style>
