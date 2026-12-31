<template>
  <div class="placeholder-visual" :style="{ '--height': `${height}px` }">
    <!-- Shape of the missing visuals, in grey and without any labels, so that nobody takes them for data -->
    <div class="ghosts" aria-hidden="true">
      <div v-for="(visual, v) in [visuals].flat()" :key="v" class="ghost" :class="`ghost-${visual}`">
        <template v-if="BARS[visual]">
          <span v-for="([bottom, size], i) in BARS[visual]" :key="i">
            <i :style="{ bottom: `${bottom}%`, height: `${size}%` }" />
          </span>
        </template>
        <template v-else-if="visual === 'stripes'">
          <span v-for="(shade, i) in STRIPES" :key="i" :style="{ opacity: shade }" />
        </template>
        <svg v-else-if="visual === 'lines'" viewBox="0 0 120 100" preserveAspectRatio="none">
          <path v-for="(line, i) in LINES" :key="i" :d="line" vector-effect="non-scaling-stroke" />
        </svg>
        <template v-else-if="visual === 'figures'">
          <span v-for="i in 8" :key="i"><i /><i /><i /></span>
        </template>
        <template v-else>
          <span v-for="i in 78" :key="i" :style="{ opacity: (i - 1) % 13 ? 0.35 + 0.65 * STRIPES[i % 40] : 1 }" />
        </template>
      </div>
    </div>
    <div class="placeholder-text">
      <strong>{{ title ?? t('missing.title') }}</strong>
      <p>{{ text }}</p>
      <slot />
      <template v-if="alternative">
        <p class="placeholder-nearby">{{ t('change.nearby') }}</p>
        <router-link :to="$lp(`/station/${alternative.id}${tabPath(tab)}`)" class="btn btn-light btn-sm">
          {{ alternative.name }} ({{ format.distance(alternative.distance / 1000) }})
        </router-link>
      </template>
    </div>
  </div>
</template>

<script lang="ts">
export type Visual = 'temperature' | 'difference' | 'precipitation' | 'stripes' | 'lines' | 'figures' | 'table';

/** Position and height of the bars in percent */
const year = (points: number) =>
  Array.from({ length: points }, (_, i) => (1 - Math.cos(((i + 0.3) / points) * 2 * Math.PI)) / 2);
const BARS: Partial<Record<Visual, number[][]>> = {
  temperature: year(12).map((s) => [8 + 42 * s, 20 + 16 * s]),
  difference: [18, -14, 34, 22, 12, 26, 44, 30, 38, 24, 14, -20].map((v) => (v < 0 ? [50 + v, -v] : [50, v])),
  precipitation: [46, 38, 42, 34, 60, 68, 78, 64, 48, 52, 44, 56].map((v) => [0, v])
};
const STRIPES = Array.from({ length: 40 }, (_, i) => 0.3 + 0.7 * Math.abs(Math.sin(i * 1.7) * Math.cos(i * 0.6)));
const LINES = [22, 40, 58].map(
  (top) =>
    `M${year(49)
      .map((v, i) => `${i * 2.5} ${(top + 26 * (1 - v)).toFixed(1)}`)
      .join('L')}`
);
</script>

<script setup lang="ts">
import { useI18n } from 'vue-i18n';
import { tabPath, type LocationTab } from '~/seo/tabs';
import type { ReferenceStation } from '~/utils/reference';
import { useFormat } from './format';

/** Takes the place of a visual without enough data and says what it would need */
withDefaults(
  defineProps<{
    visuals: Visual | Visual[];
    text: string;
    title?: string;
    /** Same as of the charts: a bit more on large screens */
    height?: number;
    /** A nearby station which has the data, and the tab to open there */
    alternative?: ReferenceStation | null;
    tab?: LocationTab;
  }>(),
  { title: undefined, height: 220, alternative: null, tab: 'overview' }
);
const { t } = useI18n();
const format = useFormat();
</script>

<style lang="scss" scoped>
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

.placeholder-visual {
  position: relative;
  display: grid;
  flex: 1;
  place-items: center;
  min-height: var(--height);

  @include media-breakpoint-up(lg) {
    min-height: calc(1.25 * var(--height));
  }
}

.ghosts {
  --fade: 210px;
  position: absolute;
  inset: 0;
  display: flex;
  gap: 3rem;
  // Fades out behind the text
  mask-image: radial-gradient(ellipse var(--fade) 75% at center, rgb(0 0 0 / 12%) 45%, #000 100%);

  @include media-breakpoint-up(md) {
    --fade: 340px;
  }

  // One is enough on small screens
  @include media-breakpoint-down(lg) {
    > :not(:first-child) {
      display: none;
    }
  }
}

.ghost {
  --shade: #dde4ed;
  display: flex;
  flex: 1 1 0;
  min-width: 0;
}

.ghost-temperature,
.ghost-difference,
.ghost-precipitation,
.ghost-lines {
  border-bottom: 1px solid var(--ms-surface-2);
  background: repeating-linear-gradient(to bottom, var(--ms-surface-2) 0 1px, transparent 1px 25%);
}

.ghost-temperature,
.ghost-difference,
.ghost-precipitation {
  > span {
    position: relative;
    flex: 1;
  }

  i {
    position: absolute;
    right: 19%;
    left: 19%;
    max-width: 44px;
    margin: 0 auto;
    border-radius: 5px;
    background: linear-gradient(var(--shade), var(--ms-surface-2));
  }
}

.ghost-stripes {
  overflow: hidden;
  border-radius: 10px;

  > span {
    flex: 1;
    background: var(--shade);
  }
}

.ghost-lines svg {
  width: 100%;
  height: 100%;
  fill: none;
  stroke: var(--shade);
  stroke-width: 3;
  stroke-linejoin: round;
}

.ghost-figures {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 1.5rem 0;
  align-content: center;

  > span {
    display: grid;
    gap: 0.6rem;
    padding-left: 1.25rem;
    border-left: 1px solid var(--ms-border);

    &:nth-child(4n + 1) {
      padding-left: 0;
      border-left: 0;
    }
  }

  i {
    width: 60%;
    height: 9px;
    border-radius: 5px;
    background: var(--ms-surface-2);

    &:nth-child(2) {
      width: 75%;
      height: 22px;
      border-radius: 7px;
      background: var(--shade);
    }

    &:last-child {
      width: 45%;
    }
  }
}

.ghost-table {
  display: grid;
  grid-template-columns: 2fr repeat(12, 1fr);
  grid-auto-rows: 1fr;
  gap: 4px;

  > span {
    border-radius: 4px;
    background: var(--shade);

    &:nth-child(13n + 1) {
      align-self: center;
      width: 70%;
      height: 9px;
      background: var(--ms-surface-2);
    }
  }
}

.placeholder-text {
  position: relative;
  max-width: 400px;
  padding: 1.25rem 1rem;
  text-align: center;

  strong {
    color: var(--ms-ink);
    font-size: 1rem;
    font-weight: 600;
  }

  p {
    margin: 0.25rem 0 0;
    color: var(--ms-muted);
    font-size: 0.875rem;
    line-height: 1.5;
    text-wrap: balance;
  }

  .placeholder-nearby {
    margin: 0.9rem 0 0.5rem;
  }
}
</style>

<i18n src="./location.i18n.json" />
