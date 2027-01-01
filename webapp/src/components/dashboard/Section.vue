<template>
  <section :id="id" class="dash-section" :class="{ first }">
    <header class="dash-section-header">
      <div class="dash-section-title">
        <div class="dash-section-heading">
          <h2>{{ title }}</h2>
          <!-- Small buttons right after the title -->
          <slot name="tools" />
        </div>
        <p v-if="subtitle">{{ subtitle }}</p>
      </div>
      <slot name="actions" />
    </header>
    <div class="dash-section-body">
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
    title: String,
    /** What the title covers, like a period */
    subtitle: String,
    /** The first section of a page has no ruler above */
    first: Boolean
  }
});
</script>

<style lang="scss">
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

/* Section of a dashboard: one per chart, separated by a ruler */
.dash-section {
  margin-top: 2.5rem;
  padding-top: 2rem;
  border-top: 1px solid var(--ms-border);

  @include media-breakpoint-down(sm) {
    margin-top: 1.75rem;
    padding-top: 1.25rem;
  }

  // The heading is a group of its own only for the markup
  &-title {
    display: contents;
  }

  &-heading {
    // Above a chart whose legend shares the row
    position: relative;
    z-index: 1;
    display: flex;
    gap: 0.35rem;
    align-items: center;
    justify-self: start;
    max-width: 100%;

    h2 {
      min-width: 0;
    }
  }

  // The first one of a page
  &.first {
    margin-top: 0;
    padding-top: 0;
    border-top: 0;
  }

  &-header {
    // Title and actions in the first row, the subtitle has the second one for itself
    display: grid;
    grid-template-rows: minmax(2.25rem, auto);
    grid-template-columns: minmax(0, 1fr) auto;
    align-items: center;
    column-gap: 0.75rem;
    margin-bottom: 1.25rem;

    @include media-breakpoint-down(sm) {
      margin-bottom: 0.75rem;
    }

    h2 {
      margin: 0;
      color: var(--ms-ink);
      font-size: 1.5rem;
      font-weight: 700;
      letter-spacing: -0.025em;
      line-height: 1.25;

      // Room for the actions next to it
      @include media-breakpoint-down(sm) {
        font-size: 1.25rem;
      }
    }

    p {
      grid-row: 2;
      grid-column: 1 / -1;
      margin: 0;
      color: var(--ms-muted);
      font-size: 0.875rem;
      line-height: 1.4;
    }

    // Actions (dropdowns, …) sit at the right end
    > :not(.dash-section-title) {
      grid-row: 1;
      grid-column: 2;
    }
  }
}

/* Two related sections next to each other, below a common ruler; one alone takes the full width */
.dash-pair {
  @include media-breakpoint-up(lg) {
    display: flex;
    gap: 3rem;

    &:has(> .dash-section) {
      margin-top: 2.5rem;
      padding-top: 2rem;
      border-top: 1px solid var(--ms-border);
    }

    > .dash-section {
      flex: 1 1 0;
      min-width: 0;
      margin-top: 0;
      padding-top: 0;
      border-top: 0;
    }
  }
}

/* An ad between two sections; without one there's no gap */
.dash-slot > :not(:empty) {
  margin-top: 2.5rem;
}

/* A chart's legend (top right) shares the row with the title, if there's nothing else in it */
.dash-section-header:not(:has(> :not(.dash-section-title))) + .dash-section-body:has(> .chart-with-legend:first-child) {
  @include media-breakpoint-up(sm) {
    margin-top: -3.35rem;
  }
}

/* Key figures above the charts of a section */
.section-kpis {
  margin: 1.75rem 0 2.5rem;

  @include media-breakpoint-down(sm) {
    margin: 1rem 0 1.5rem;
  }
}

/* Two charts of a section next to each other; one alone takes the full width */
.chart-pair {
  display: flex;
  flex-direction: column;
  gap: 1.25rem 3rem;

  @include media-breakpoint-up(lg) {
    flex-direction: row;
  }

  > div {
    flex: 1 1 0;
    min-width: 0;
  }
}

/* With or without a button, so that two titles next to each other line up */
.chart-title {
  display: flex;
  min-height: 30px;
  gap: 0.25rem;
  align-items: center;
  margin: 0 0 0.4rem;
  color: var(--ms-muted);
  font-size: 0.8rem;
  font-weight: 600;
}

/* Explanation below a chart */
.chart-note {
  margin: 0.75rem 0 0;
  color: var(--ms-muted);
  font-size: 0.8rem;
  line-height: 1.5;
}

/* Link to a page with more details, in the header of a section */
.section-link {
  display: inline-flex;
  flex-shrink: 0;
  gap: 0.35rem;
  align-items: center;
  font-size: 0.85rem;
  font-weight: 600;
  text-decoration: none;

  svg {
    font-size: 0.7rem;
    transition: transform 0.15s;
  }

  &:hover svg {
    transform: translateX(2px);
  }
}
</style>
