<template>
  <section :id="id" class="dash-card">
    <header class="dash-card-header">
      <h2>{{ title }}</h2>
      <slot name="actions" />
    </header>
    <div class="dash-card-body">
      <slot />
    </div>
  </section>
</template>

<script lang="ts">
import { defineComponent } from 'vue';

export default defineComponent({
  name: 'Section',

  props: {
    id: String,
    title: String
  }
});
</script>

<style lang="scss">
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

/* Dashboard card: one per chart (also used for the climate chart) */
.dash-card {
  margin-top: 1rem;
  border: 1px solid var(--ms-border);
  border-radius: var(--ms-radius-lg);
  background: #fff;
  box-shadow: var(--ms-shadow-sm);

  // Edge to edge on phones
  @include media-breakpoint-down(sm) {
    margin-right: -0.75rem;
    margin-left: -0.75rem;
    border-right: 0;
    border-left: 0;
    border-radius: 0;
    box-shadow: none;

    // Stacked cards share one divider instead of two lines with a gap
    & + & {
      margin-top: 0;
      border-top: 0;
    }
  }

  &-header {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    min-height: 3.25rem;
    padding: 0.85rem 1.25rem 0;

    h2 {
      margin: 0;
      color: var(--ms-ink);
      font-size: 1.05rem;
      font-weight: 600;
      letter-spacing: -0.01em;
    }

    // Actions (dropdowns, …) sit at the right end
    > :not(h2) {
      margin-left: auto;
    }
  }

  &-body {
    padding: 0.75rem 1.25rem 1.25rem;

    // A chart's legend (top right) shares the row with the card title
    &:has(> .chart:first-child) {
      @include media-breakpoint-up(sm) {
        margin-top: -3.15rem;
      }
    }

    @include media-breakpoint-down(sm) {
      padding-right: 0.75rem;
      padding-left: 0.75rem;
    }
  }
}

/* "Updated: …" below the charts */
.dash-updated {
  margin-top: 0.75rem;
  color: var(--ms-subtle);
  font-size: 0.8rem;
  text-align: right;
}
</style>
