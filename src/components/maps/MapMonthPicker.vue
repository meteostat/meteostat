<template>
  <div ref="root" class="map-month-picker" @keydown.esc="close(true)">
    <slot v-bind="{ togglePopover: toggle }" />
    <!-- Above the button, like the day calendar (v-calendar has no month picker) -->
    <div v-if="open" class="map-month-popover" :class="placement" role="dialog" :aria-label="label">
      <header class="map-month-head">
        <button
          type="button"
          class="map-month-arrow"
          :title="labels.previousYear"
          :aria-label="labels.previousYear"
          :disabled="year <= minDate.getFullYear()"
          @click="year--"
        >
          <icon :icon="['fas', 'chevron-left']" />
        </button>
        <strong class="map-month-year" aria-live="polite">{{ year }}</strong>
        <button
          type="button"
          class="map-month-arrow"
          :title="labels.nextYear"
          :aria-label="labels.nextYear"
          :disabled="year >= maxDate.getFullYear()"
          @click="year++"
        >
          <icon :icon="['fas', 'chevron-right']" />
        </button>
      </header>
      <div ref="grid" class="map-month-grid">
        <button
          v-for="month in months"
          :key="month.index"
          type="button"
          class="map-month"
          :class="{ selected: month.selected, current: month.current }"
          :disabled="month.disabled"
          :aria-pressed="month.selected"
          :aria-label="month.long"
          @click="pick(month.index)"
        >
          {{ month.short }}
        </button>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, type PropType } from 'vue';

export interface MapMonthPickerLabels {
  previousYear: string;
  nextYear: string;
}

/** Number of a month, comparable across years */
const monthNumber = (date: Date): number => date.getFullYear() * 12 + date.getMonth();

/**
 * Month selection in a popover: the months of a year, the year switched with arrows. Used like
 * v-calendar's DatePicker: v-model is a date (the 1st of the picked month), and the default slot
 * gets `togglePopover` for the button that opens it.
 */
export default defineComponent({
  name: 'MapMonthPicker',

  props: {
    modelValue: {
      type: Date,
      required: true
    },
    minDate: {
      type: Date,
      required: true
    },
    maxDate: {
      type: Date,
      required: true
    },
    locale: {
      type: String,
      default: 'en'
    },
    labels: {
      type: Object as PropType<MapMonthPickerLabels>,
      required: true
    },
    /** Aligned to the button's left (start) or right edge (end) */
    placement: {
      type: String as PropType<'top-start' | 'top-end'>,
      default: 'top-start'
    }
  },

  emits: ['update:modelValue'],

  data() {
    return {
      open: false,
      /** Year shown in the popover */
      year: this.modelValue.getFullYear()
    };
  },

  computed: {
    months(): Array<{
      index: number;
      short: string;
      long: string;
      selected: boolean;
      current: boolean;
      disabled: boolean;
    }> {
      const short = new Intl.DateTimeFormat(this.locale, { month: 'short' });
      const long = new Intl.DateTimeFormat(this.locale, { month: 'long', year: 'numeric' });
      const [min, max, selected, current] = [this.minDate, this.maxDate, this.modelValue, new Date()].map(monthNumber);
      return Array.from({ length: 12 }, (_, index) => {
        const date = new Date(this.year, index, 1);
        const number = monthNumber(date);
        return {
          index,
          short: short.format(date),
          long: long.format(date),
          selected: number === selected,
          current: number === current,
          disabled: number < min || number > max
        };
      });
    },

    label(): string {
      return new Intl.DateTimeFormat(this.locale, { year: 'numeric' }).format(new Date(this.year, 0, 1));
    }
  },

  beforeUnmount() {
    document.removeEventListener('pointerdown', this.onOutside);
  },

  methods: {
    toggle() {
      if (this.open) {
        this.close();
        return;
      }
      this.year = this.modelValue.getFullYear();
      this.open = true;
      document.addEventListener('pointerdown', this.onOutside);
      // Keyboard: start at the selected month
      this.$nextTick(() => {
        const grid = this.$refs.grid as HTMLElement | undefined;
        (
          grid?.querySelector<HTMLElement>('.selected') ?? grid?.querySelector<HTMLElement>('.map-month:enabled')
        )?.focus();
      });
    },

    close(restoreFocus = false) {
      if (!this.open) return;
      this.open = false;
      document.removeEventListener('pointerdown', this.onOutside);
      if (restoreFocus) (this.$refs.root as HTMLElement | undefined)?.querySelector<HTMLElement>('button')?.focus();
    },

    pick(month: number) {
      this.$emit('update:modelValue', new Date(this.year, month, 1));
      this.close(true);
    },

    onOutside(event: Event) {
      if (!(this.$refs.root as HTMLElement | undefined)?.contains(event.target as Node)) this.close();
    }
  }
});
</script>

<style lang="scss" scoped>
@import 'bootstrap/scss/functions';
@import '~/style/variables';
@import 'bootstrap/scss/variables';

.map-month-picker {
  position: relative;
  min-width: 0;
}

/* Same frame and type as the day calendar (MapDate.vue, style/calendar.scss) */
.map-month-popover {
  position: absolute;
  bottom: calc(100% + 0.5rem);
  z-index: 10;
  width: 252px;
  padding: 0.5rem 0.6rem 0.6rem;
  border: 1px solid var(--ms-border);
  border-radius: 12px;
  background: #fff;
  box-shadow:
    0 12px 32px -8px rgba(15, 27, 45, 0.22),
    0 4px 8px -4px rgba(15, 27, 45, 0.08);
  color: var(--ms-text);

  &.top-start {
    left: 0;
  }

  &.top-end {
    right: 0;
  }
}

.map-month-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.5rem;
}

.map-month-year {
  color: var(--ms-ink);
  font-size: 0.95rem;
  font-variant-numeric: tabular-nums;
  font-weight: 600;
}

.map-month-arrow {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  padding: 0;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--ms-muted);
  font-size: 0.8rem;

  &:hover:not(:disabled) {
    background: var(--ms-surface-2);
  }

  &:disabled {
    color: var(--ms-border-strong);
  }
}

.map-month-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.3rem;
}

.map-month {
  height: 36px;
  padding: 0;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--ms-text);
  font-size: 0.875rem;
  font-weight: 500;

  &:hover:not(:disabled) {
    background: var(--ms-surface-2);
  }

  // Like "today" in the day calendar
  &.current {
    background: #d9edf9;
    color: #05649e;
  }

  &.selected {
    background: $primary;
    color: #fff;
    font-weight: 600;
  }

  &:disabled {
    color: var(--ms-border-strong);
  }
}

.map-month-arrow,
.map-month {
  &:focus-visible {
    outline: none;
    box-shadow: 0 0 0 3px rgba(var(--ms-primary-rgb), 0.2);
  }
}
</style>
