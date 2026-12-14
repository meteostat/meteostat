<template>
  <div class="map-timeline">
    <div class="map-timeline-bar">
      <div class="map-timeline-buttons">
        <button
          type="button"
          class="map-timeline-button d-none d-sm-grid"
          :title="labels.first"
          :aria-label="labels.first"
          :disabled="modelValue <= 0"
          @click="go(0)"
        >
          <icon :icon="['fas', 'backward-step']" />
        </button>
        <button
          type="button"
          class="map-timeline-button"
          :title="labels.previous"
          :aria-label="labels.previous"
          :disabled="modelValue <= 0 && !hasPrevious"
          @click="previous"
        >
          <icon :icon="['fas', 'chevron-left']" />
        </button>
        <button
          type="button"
          class="map-timeline-button map-timeline-play"
          :title="playing ? labels.pause : labels.play"
          :aria-label="playing ? labels.pause : labels.play"
          :disabled="steps.length < 2 && !hasNext"
          @click="playing ? pause() : play()"
        >
          <icon :icon="['fas', playing ? 'pause' : 'play']" />
        </button>
        <!-- Phones: previous / next around the selected time instead of the slider -->
        <button
          type="button"
          class="map-timeline-button map-timeline-phone"
          :title="labels.previous"
          :aria-label="labels.previous"
          :disabled="modelValue <= 0 && !hasPrevious"
          @click="previous"
        >
          <icon :icon="['fas', 'chevron-left']" />
        </button>
        <!-- Slot "time": e.g. a button that opens a calendar, with the time as its label -->
        <span
          class="map-timeline-time"
          aria-live="polite"
        >
          <slot
            name="time"
            :time="compactTime"
          >{{ compactTime }}</slot>
        </span>
        <button
          type="button"
          class="map-timeline-button map-timeline-phone"
          :title="labels.next"
          :aria-label="labels.next"
          :disabled="modelValue >= steps.length - 1 && !hasNext"
          @click="next"
        >
          <icon :icon="['fas', 'chevron-right']" />
        </button>
      </div>

      <!-- Track: hour ticks, labels and the slider on top -->
      <div class="map-timeline-track">
        <div
          class="map-timeline-ticks"
          aria-hidden="true"
        >
          <span
            v-for="tick in ticks"
            :key="tick.index"
            class="map-timeline-tick"
            :class="{ major: tick.label, day: tick.day, wide: tick.wide, future: tick.index > modelValue }"
            :style="{ '--position': tick.position }"
          >
            <span
              v-if="tick.label"
              class="map-timeline-label"
            >{{ tick.label }}</span>
          </span>
        </div>
        <input
          class="map-timeline-range"
          type="range"
          min="0"
          :max="Math.max(0, steps.length - 1)"
          step="1"
          :value="modelValue"
          :aria-label="labels.time"
          :aria-valuetext="bubble.title"
          :style="{ '--position': position }"
          @input="onInput"
        >
        <!-- Selected time, above the handle -->
        <div
          class="map-timeline-bubble"
          :style="{ '--position': position }"
          aria-hidden="true"
        >
          <strong>{{ bubble.title }}</strong>
          <span>{{ bubble.subtitle }}</span>
        </div>
      </div>

      <div class="map-timeline-buttons">
        <button
          type="button"
          class="map-timeline-button"
          :title="labels.next"
          :aria-label="labels.next"
          :disabled="modelValue >= steps.length - 1 && !hasNext"
          @click="next"
        >
          <icon :icon="['fas', 'chevron-right']" />
        </button>
        <button
          v-if="live"
          type="button"
          class="map-timeline-latest"
          :class="{ active: modelValue === steps.length - 1 }"
          :title="labels.latest"
          @click="go(steps.length - 1)"
        >
          <span
            class="map-timeline-live"
            aria-hidden="true"
          />
          {{ labels.now }}
        </button>
      </div>
    </div>
    <!-- Legend -->
    <slot />
  </div>
</template>

<script lang="ts">
import { defineComponent, type PropType } from 'vue';

/** Time a step is shown while playing */
const PLAY_INTERVAL = 700;
const HOUR = 60 * 60 * 1000;

/** Steps: hours, dates, months, or calendar months of any year (normals) */
export type TimelineUnit = 'hour' | 'day' | 'month' | 'calendarMonth';

export interface TimelineLabels {
  time: string;
  first: string;
  previous: string;
  next: string;
  play: string;
  pause: string;
  latest: string;
  now: string;
  localTime: string;
  /** Calendar months: the step after December (the annual normals) */
  year?: string;
}

/**
 * Timeline of the map: hourly steps (ms since epoch) and, if `live`, the latest observations as
 * the last step; or daily or monthly steps (dates or first days of months as UTC midnights, shown
 * in UTC). v-model is the index of
 * the selected step. Previous, next and playback continue into the previous or next range
 * (`hasPrevious` / `hasNext`), which the parent loads.
 */
export default defineComponent({
  name: 'MapTimeline',

  props: {
    steps: {
      type: Array as PropType<number[]>,
      required: true
    },
    modelValue: {
      type: Number,
      required: true
    },
    locale: {
      type: String,
      default: 'en'
    },
    labels: {
      type: Object as PropType<TimelineLabels>,
      required: true
    },
    /** The last step is the latest observations ("Now" button); false for past data */
    live: {
      type: Boolean,
      default: true
    },
    /** Steps are hours (local time), dates, months or calendar months (normals; UTC midnights) */
    unit: {
      type: String as PropType<TimelineUnit>,
      default: 'hour'
    },
    /** There are steps before the first one / after the last one (the previous or next day or month) */
    hasPrevious: {
      type: Boolean,
      default: false
    },
    hasNext: {
      type: Boolean,
      default: false
    },
    /** The parent is loading other steps (e.g. after `next-range`) */
    loading: {
      type: Boolean,
      default: false
    },
    /** Shown in the bubble below the time, e.g. the number of stations */
    info: {
      type: String,
      default: ''
    }
  },

  /**
   * previous-range / next-range: go to the last step of the previous range or the first step of
   * the next one (e.g. the previous or next day); the parent loads it and selects that step
   */
  /** playing: playback started (true) or stopped (false) */
  emits: ['update:modelValue', 'previous-range', 'next-range', 'playing'],

  data() {
    return {
      playing: false,
      /** While playing: the first step when the next range was requested, until it's loaded */
      waitingFor: null as number | null,
      timer: undefined as ReturnType<typeof setInterval> | undefined
    };
  },

  computed: {
    /** Position of a step on the track, 0 … 1 */
    last(): number {
      return Math.max(1, this.steps.length - 1);
    },

    position(): number {
      return this.modelValue / this.last;
    },

    ticks(): Array<{ index: number; position: number; label: string; day: boolean; wide: boolean }> {
      if (this.unit === 'day') return this.dayTicks;
      if (this.unit === 'month' || this.unit === 'calendarMonth') return this.monthTicks;
      const weekday = new Intl.DateTimeFormat(this.locale, { weekday: 'short' });
      const isLatest = (index: number) =>
        this.live && index === this.steps.length - 1 && this.steps[index] % HOUR !== 0;
      return this.steps.map((time, index) => {
        const hour = new Date(time).getHours();
        const day = hour === 0 && !isLatest(index);
        // Labels every 6 hours (every 12 on narrow screens: "wide"), the weekday at midnight
        const major = !isLatest(index) && hour % 6 === 0;
        return {
          index,
          position: index / this.last,
          label: day ? weekday.format(time) : major ? String(hour) : '',
          day,
          wide: day || hour % 12 === 0
        };
      });
    },

    /** Dates: the month at the 1st, the day of the month on Mondays */
    dayTicks(): Array<{ index: number; position: number; label: string; day: boolean; wide: boolean }> {
      const month = new Intl.DateTimeFormat(this.locale, { month: 'short', timeZone: 'UTC' });
      return this.steps.map((time, index) => {
        const date = new Date(time);
        const first = date.getUTCDate() === 1;
        const monday = date.getUTCDay() === 1;
        return {
          index,
          position: index / this.last,
          label: first ? month.format(time) : monday ? String(date.getUTCDate()) : '',
          day: first,
          wide: first || monday
        };
      });
    },

    /** Months: each one's name (every third one on narrow screens), January marked as the year's start */
    monthTicks(): Array<{ index: number; position: number; label: string; day: boolean; wide: boolean }> {
      const month = new Intl.DateTimeFormat(this.locale, { month: 'short', timeZone: 'UTC' });
      return this.steps.map((time, index) => {
        const number = new Date(time).getUTCMonth();
        // Calendar months: the year after December
        if (this.isYear(time)) {
          return { index, position: index / this.last, label: this.labels.year!, day: true, wide: true };
        }
        return {
          index,
          position: index / this.last,
          label: month.format(time),
          day: number === 0,
          wide: number % 3 === 0
        };
      });
    },

    /** Phones: e.g. "Sat 01:00 PM" (live), "Dec 5, 01:00 PM" (hourly), "Sat, Dec 5" (daily) or "Dec 2026" (monthly) */
    compactTime(): string {
      const time = this.steps[this.modelValue];
      if (time === undefined) return '';
      if (this.unit === 'calendarMonth') return this.monthName(time);
      if (this.unit === 'month') {
        return new Date(time).toLocaleDateString(this.locale, { month: 'short', year: 'numeric', timeZone: 'UTC' });
      }
      if (this.unit === 'day') {
        return new Date(time).toLocaleDateString(this.locale, {
          weekday: 'short',
          day: 'numeric',
          month: 'short',
          timeZone: 'UTC'
        });
      }
      return new Date(time).toLocaleString(this.locale, {
        weekday: this.live ? 'short' : undefined,
        day: this.live ? undefined : 'numeric',
        month: this.live ? undefined : 'short',
        hour: '2-digit',
        minute: '2-digit'
      });
    },

    bubble(): { title: string; subtitle: string } {
      const time = this.steps[this.modelValue];
      if (time === undefined) return { title: '', subtitle: '' };
      if (this.unit === 'calendarMonth') return { title: this.monthName(time), subtitle: this.info };
      if (this.unit === 'month') {
        const month = new Date(time).toLocaleDateString(this.locale, { month: 'long', year: 'numeric', timeZone: 'UTC' });
        return { title: month, subtitle: this.info };
      }
      if (this.unit === 'day') {
        const date = new Date(time).toLocaleDateString(this.locale, {
          weekday: 'short',
          day: 'numeric',
          month: 'short',
          timeZone: 'UTC'
        });
        return { title: date, subtitle: this.info };
      }
      const title = new Date(time).toLocaleString(this.locale, {
        weekday: 'short',
        day: 'numeric',
        month: 'short',
        hour: '2-digit',
        minute: '2-digit'
      });
      const latest = this.live && this.modelValue === this.steps.length - 1;
      const subtitle = [latest ? this.labels.latest : this.labels.localTime, this.info].filter(Boolean).join(' · ');
      return { title, subtitle };
    }
  },

  watch: {
    playing(playing: boolean) {
      this.$emit('playing', playing);
    },

    steps() {
      // New data while playing: keep going from the current step
      if (this.modelValue > this.steps.length - 1) this.go(this.steps.length - 1);
    },

    loading(loading: boolean) {
      if (loading || this.waitingFor === null) return;
      // The next range didn't load (same steps as before): stop instead of retrying
      if (this.steps[0] === this.waitingFor) this.pause();
      this.waitingFor = null;
    }
  },

  beforeUnmount() {
    this.pause();
  },

  methods: {
    go(index: number) {
      const clamped = Math.max(0, Math.min(index, this.steps.length - 1));
      if (clamped !== this.modelValue) this.$emit('update:modelValue', clamped);
    },

    onInput(event: Event) {
      this.pause();
      this.go(Number((event.target as HTMLInputElement).value));
    },

    /** Calendar months: the step after December (in the next year) is the year */
    isYear(time: number): boolean {
      const first = this.steps[0];
      return (
        this.unit === 'calendarMonth' &&
        this.labels.year !== undefined &&
        first !== undefined &&
        new Date(time).getUTCFullYear() > new Date(first).getUTCFullYear()
      );
    },

    /** Name of a calendar month, e.g. "September", or the year label */
    monthName(time: number): string {
      if (this.isYear(time)) return this.labels.year!;
      return new Date(time).toLocaleDateString(this.locale, { month: 'long', timeZone: 'UTC' });
    },

    previous() {
      if (this.modelValue > 0) this.go(this.modelValue - 1);
      else if (this.hasPrevious) this.$emit('previous-range');
    },

    next() {
      if (this.modelValue < this.steps.length - 1) this.go(this.modelValue + 1);
      else if (this.hasNext) this.$emit('next-range');
    },

    play() {
      // From the start if the latest step is selected (and there's nothing after it)
      if (this.modelValue >= this.steps.length - 1 && !this.hasNext) this.go(0);
      this.playing = true;
      this.timer = setInterval(() => {
        // Wait for the next range
        if (this.waitingFor !== null || this.loading) return;
        if (this.modelValue < this.steps.length - 1) {
          this.go(this.modelValue + 1);
        } else if (this.hasNext) {
          // Continue with the next day or month
          this.waitingFor = this.steps[0];
          this.$emit('next-range');
        } else {
          this.pause();
        }
      }, PLAY_INTERVAL);
    },

    pause() {
      this.playing = false;
      this.waitingFor = null;
      clearInterval(this.timer);
    }
  }
});
</script>

<style lang="scss" scoped>
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

// Slider thumb; ticks and the bubble use the same geometry
$thumb: 14px;

.map-timeline {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 0.4rem;
  min-width: 0;
}

.map-timeline-bar {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  height: 52px;
  padding: 0 0.45rem;
  border: 1px solid var(--ms-border);
  border-radius: var(--ms-radius-lg);
  background: rgba(255, 255, 255, 0.96);
  box-shadow: var(--ms-shadow);
  backdrop-filter: blur(8px);
}

.map-timeline-buttons {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 0.1rem;
}

.map-timeline-button {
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
    color: var(--ms-ink);
  }

  &:disabled {
    color: var(--ms-border-strong);
  }

  &:focus-visible {
    outline: 2px solid var(--ms-primary);
    outline-offset: 1px;
  }
}

.map-timeline-time,
.map-timeline-button.map-timeline-phone {
  display: none;
}

/*
 * Phones: only the play button and the selected time, in a small pill. The component's box is
 * dissolved (display: contents), so the page can place the pill and the legend separately.
 */
@include media-breakpoint-down(md) {
  .map-timeline {
    display: contents;
  }

  .map-timeline-bar {
    gap: 0;
    height: 40px;
    padding: 0 0.25rem;
    border-radius: 999px;
  }

  .map-timeline-track,
  .map-timeline-buttons:last-child,
  .map-timeline-button:not(.map-timeline-play, .map-timeline-phone) {
    display: none;
  }

  .map-timeline-buttons {
    gap: 0;
  }

  .map-timeline-button.map-timeline-phone {
    display: grid;
    width: 30px;
    height: 30px;
    border-radius: 50%;
    font-size: 0.75rem;
  }

  .map-timeline-play {
    width: 30px;
    height: 30px;
    margin: 0 0.2rem 0 0;
    font-size: 0.7rem;
  }

  .map-timeline-time {
    display: inline;
    color: var(--ms-ink);
    font-size: 0.85rem;
    font-variant-numeric: tabular-nums;
    font-weight: 600;
    white-space: nowrap;
  }
}

.map-timeline-play {
  width: 34px;
  height: 34px;
  margin-left: 0.15rem;
  border-radius: 50%;
  background: var(--ms-ink);
  color: #fff;

  &:hover:not(:disabled) {
    background: #000;
    color: #fff;
  }
}

.map-timeline-latest {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  height: 30px;
  margin-left: 0.15rem;
  padding: 0 0.65rem;
  border: 1px solid var(--ms-border);
  border-radius: 999px;
  background: #fff;
  color: var(--ms-muted);
  font-size: 0.75rem;
  font-weight: 600;
  white-space: nowrap;

  &:hover {
    border-color: var(--ms-border-strong);
    color: var(--ms-ink);
  }

  &.active {
    border-color: rgba($success, 0.35);
    background: rgba($success, 0.08);
    color: darken($success, 10%);
  }

  &:focus-visible {
    outline: 2px solid var(--ms-primary);
    outline-offset: 1px;
  }
}

.map-timeline-live {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--ms-border-strong);

  .active & {
    background: $success;
    box-shadow: 0 0 0 3px rgba($success, 0.18);
  }
}

/* Track */
.map-timeline-track {
  position: relative;
  flex: 1;
  min-width: 0;
  height: 100%;
}

.map-timeline-ticks {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

// Position along the slider's usable width (the thumb's center never reaches the edges)
@mixin along-track {
  left: calc(#{$thumb * 0.5} + (100% - #{$thumb}) * var(--position));
}

.map-timeline-tick {
  @include along-track;

  position: absolute;
  bottom: 12px;
  width: 1px;
  height: 5px;
  background: var(--ms-border-strong);

  &.major {
    height: 8px;
    background: var(--ms-subtle);
  }

  &.day {
    height: 12px;
    background: var(--ms-muted);
  }

  &.future {
    opacity: 0.5;
  }
}

.map-timeline-label {
  position: absolute;
  bottom: calc(100% + 2px);
  left: 0;
  transform: translateX(-50%);
  color: var(--ms-muted);
  font-size: 0.68rem;
  font-variant-numeric: tabular-nums;
  line-height: 1;
  white-space: nowrap;

  .day & {
    color: var(--ms-ink);
    font-weight: 600;
  }
}

// Narrow screens: labels every 12 hours
@include media-breakpoint-down(sm) {
  .map-timeline-tick:not(.wide) .map-timeline-label {
    display: none;
  }
}

.map-timeline-range {
  position: absolute;
  right: 0;
  bottom: 4px;
  left: 0;
  width: 100%;
  height: 20px;
  margin: 0;
  background: transparent;
  cursor: pointer;
  appearance: none;

  &::-webkit-slider-runnable-track {
    height: 2px;
    border-radius: 1px;
    background: linear-gradient(
      to right,
      var(--ms-ink) 0,
      var(--ms-ink) calc(#{$thumb * 0.5} + (100% - #{$thumb}) * var(--position)),
      var(--ms-border) 0
    );
  }

  &::-moz-range-track {
    height: 2px;
    border-radius: 1px;
    background: var(--ms-border);
  }

  &::-moz-range-progress {
    height: 2px;
    background: var(--ms-ink);
  }

  &::-webkit-slider-thumb {
    width: $thumb;
    height: $thumb;
    margin-top: -6px;
    border: 2px solid #fff;
    border-radius: 50%;
    background: var(--ms-ink);
    box-shadow: 0 1px 4px rgba(15, 27, 45, 0.35);
    appearance: none;
  }

  &::-moz-range-thumb {
    width: $thumb;
    height: $thumb;
    border: 2px solid #fff;
    border-radius: 50%;
    background: var(--ms-ink);
    box-shadow: 0 1px 4px rgba(15, 27, 45, 0.35);
  }

  &:focus-visible {
    outline: none;

    &::-webkit-slider-thumb {
      box-shadow: 0 0 0 3px rgba(var(--ms-primary-rgb), 0.45);
    }

    &::-moz-range-thumb {
      box-shadow: 0 0 0 3px rgba(var(--ms-primary-rgb), 0.45);
    }
  }
}

.map-timeline-bubble {
  @include along-track;

  position: absolute;
  bottom: calc(100% + 10px);
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 0.3rem 0.6rem;
  border: 1px solid var(--ms-border);
  border-radius: 8px;
  background: #fff;
  box-shadow: var(--ms-shadow);
  line-height: 1.2;
  white-space: nowrap;
  // Centered on the handle, but kept inside the track at both ends
  transform: translateX(calc(var(--position) * -100%));
  pointer-events: none;

  strong {
    color: var(--ms-ink);
    font-size: 0.8rem;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }

  span {
    color: var(--ms-subtle);
    font-size: 0.65rem;
  }

  // Phones: only the time
  @include media-breakpoint-down(md) {
    padding: 0.25rem 0.55rem;

    strong {
      font-size: 0.75rem;
    }

    span {
      display: none;
    }
  }

  // Pointer to the handle
  &::after {
    content: '';
    position: absolute;
    top: 100%;
    left: clamp(10px, calc(var(--position) * 100%), calc(100% - 10px));
    border: 5px solid transparent;
    border-top-color: #fff;
    transform: translateX(-50%);
    filter: drop-shadow(0 1px 0 var(--ms-border));
  }
}
</style>
