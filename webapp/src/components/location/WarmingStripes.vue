<template>
  <figure class="warming-stripes">
    <div
      ref="bars"
      class="warming-stripes-bars"
      role="img"
      :aria-label="label"
      :style="{ minHeight: `${height}px` }"
      @pointermove="onMove"
      @pointerdown="onMove"
      @pointerleave="hovered = null"
    >
      <span
        v-for="(stripe, i) in stripes"
        :key="stripe.year"
        :style="{ background: stripe.color }"
        :class="{ dimmed: hovered !== null && hovered !== i }"
      />
      <!-- Year and temperature of the stripe under the pointer -->
      <div v-if="current" class="warming-stripes-tooltip" :style="tooltipStyle">
        <strong>{{ current.year }}</strong>
        <span v-if="current.value === null">{{ t('$phrases.noData') }}</span>
        <template v-else>
          <span>{{ format.temp(current.value) }}</span>
          <span>{{ format.tempDiff(current.anomaly ?? 0) }}</span>
        </template>
      </div>
    </div>
    <div class="warming-stripes-axis" aria-hidden="true">
      <span v-for="tick in ticks" :key="tick.year" :style="{ left: `${tick.position * 100}%` }" :class="tick.align">{{
        tick.year
      }}</span>
    </div>
  </figure>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { useI18n } from 'vue-i18n';
import { stripeTicks } from '~/components/charts/image';
import type { Stripe } from '~/utils/climate';
import { useFormat } from './format';

/** Warming stripes: one bar per year, with the values on hover or touch */
const props = withDefaults(defineProps<{ stripes: Stripe[]; label: string; height?: number }>(), { height: 180 });
const { t } = useI18n();
const format = useFormat();

const bars = ref<HTMLElement>();
const hovered = ref<number | null>(null);
const current = computed(() => (hovered.value === null ? null : props.stripes[hovered.value]));

function onMove(event: PointerEvent) {
  const { left, width } = bars.value!.getBoundingClientRect();
  const index = Math.floor(((event.clientX - left) / width) * props.stripes.length);
  hovered.value = Math.min(props.stripes.length - 1, Math.max(0, index));
}

const tooltipStyle = computed(() => {
  const position = (((hovered.value ?? 0) + 0.5) / props.stripes.length) * 100;
  // Stays inside the figure at its edges
  return { left: `${position}%`, transform: `translateX(-${position}%)` };
});

const ticks = computed(() => stripeTicks(props.stripes));
</script>

<style lang="scss" scoped>
.warming-stripes {
  margin: 0;
}

.warming-stripes-bars {
  position: relative;
  display: flex;
  border-radius: 10px;
  touch-action: pan-y;

  > span {
    flex: 1 1 0;
    transition: opacity 0.1s;

    &:first-child {
      border-radius: 10px 0 0 10px;
    }

    &:nth-last-child(1 of span) {
      border-radius: 0 10px 10px 0;
    }

    &.dimmed {
      opacity: 0.72;
    }
  }
}

.warming-stripes-tooltip {
  position: absolute;
  bottom: 0.6rem;
  display: flex;
  gap: 0.6rem;
  padding: 0.4rem 0.65rem;
  border-radius: 8px;
  background: rgba(15, 27, 45, 0.92);
  color: rgba(255, 255, 255, 0.85);
  font-size: 0.8rem;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  pointer-events: none;

  strong {
    color: #fff;
    font-weight: 600;
  }
}

.warming-stripes-axis {
  position: relative;
  height: 1.2rem;
  margin-top: 0.4rem;
  color: var(--ms-muted);
  font-size: 0.75rem;
  font-variant-numeric: tabular-nums;

  span {
    position: absolute;

    &.center {
      transform: translateX(-50%);
    }

    &.end {
      transform: translateX(-100%);
    }
  }
}
</style>
