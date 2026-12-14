<template>
  <div
    ref="root"
    class="map-info"
    @keydown.esc="close(true)"
  >
    <button
      ref="button"
      type="button"
      class="map-info-button"
      :class="{ open }"
      :title="labels.title"
      :aria-label="labels.title"
      aria-haspopup="dialog"
      :aria-expanded="open"
      :aria-controls="open ? panelId : undefined"
      @click="toggle()"
    >
      <icon :icon="['fas', 'circle-info']" />
    </button>

    <div
      v-if="open"
      :id="panelId"
      ref="panel"
      class="map-info-panel"
      role="dialog"
      :aria-labelledby="`${panelId}-title`"
      tabindex="-1"
    >
      <header class="map-info-head">
        <h2 :id="`${panelId}-title`">
          {{ labels.title }}
        </h2>
        <button
          type="button"
          class="btn-close"
          :aria-label="labels.close"
          @click="close(true)"
        />
      </header>
      <p
        v-if="intro"
        class="map-info-intro"
      >
        {{ intro }}
      </p>
      <section
        v-for="section in sections"
        :key="section.heading"
        class="map-info-section"
      >
        <span
          class="map-info-icon"
          aria-hidden="true"
        >
          <icon :icon="['fas', section.icon]" />
        </span>
        <div>
          <h3>{{ section.heading }}</h3>
          <p>{{ section.text }}</p>
        </div>
      </section>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, type PropType } from 'vue';

export interface MapInfoLabels {
  title: string;
  close: string;
}

export interface MapInfoSection {
  /** FontAwesome icon (registered in app.ts) */
  icon: string;
  heading: string;
  text: string;
}

let instances = 0;

/** Button under the map tools that opens a description of what the maps can do */
export default defineComponent({
  name: 'MapInfo',

  props: {
    labels: {
      type: Object as PropType<MapInfoLabels>,
      required: true
    },
    intro: {
      type: String,
      default: ''
    },
    sections: {
      type: Array as PropType<MapInfoSection[]>,
      required: true
    }
  },

  data() {
    return {
      open: false,
      panelId: `map-info-${++instances}`
    };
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
      this.open = true;
      document.addEventListener('pointerdown', this.onOutside);
      this.$nextTick(() => (this.$refs.panel as HTMLElement | undefined)?.focus());
    },

    close(restoreFocus = false) {
      if (!this.open) return;
      this.open = false;
      document.removeEventListener('pointerdown', this.onOutside);
      if (restoreFocus) (this.$refs.button as HTMLElement).focus();
    },

    onOutside(event: Event) {
      if (!(this.$refs.root as HTMLElement).contains(event.target as Node)) this.close();
    }
  }
});
</script>

<style lang="scss" scoped>
// Not positioned: the panel is placed relative to the column of map buttons (its top)
.map-info {
  position: static;
}

// Same look as Leaflet's zoom control and the other map buttons
.map-info-button {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  padding: 0;
  border: 2px solid rgba(0, 0, 0, 0.2);
  border-radius: 4px;
  background: #fff;
  background-clip: padding-box;
  color: var(--ms-ink);
  font-size: 0.9rem;

  &:hover,
  &.open {
    background-color: #f4f4f4;
  }

  &:focus-visible {
    outline: 2px solid var(--ms-primary);
    outline-offset: 1px;
  }
}

// Left of the map buttons, like the map options; the page may limit its height to the map
.map-info-panel {
  position: absolute;
  top: 0;
  right: calc(100% + 0.5rem);
  width: min(360px, calc(100vw - 5rem));
  max-height: min(70vh, 560px);
  overflow-y: auto;
  padding: 0.8rem 0.95rem 0.4rem;
  border: 1px solid var(--ms-border);
  border-radius: var(--ms-radius-lg);
  background: #fff;
  box-shadow:
    0 12px 32px -8px rgba(15, 27, 45, 0.22),
    0 4px 8px -4px rgba(15, 27, 45, 0.08);
  overscroll-behavior: contain;

  &:focus {
    outline: none;
  }
}

.map-info-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 0.35rem;

  h2 {
    margin: 0;
    color: var(--ms-ink);
    font-size: 1rem;
    font-weight: 600;
  }

  .btn-close {
    font-size: 0.65rem;
  }
}

.map-info-intro {
  margin-bottom: 0.7rem;
  color: var(--ms-muted);
  font-size: 0.82rem;
  line-height: 1.4;
}

.map-info-section {
  display: flex;
  gap: 0.65rem;
  padding: 0.55rem 0;
  border-top: 1px solid var(--ms-border);

  h3 {
    margin: 0 0 0.15rem;
    color: var(--ms-ink);
    font-size: 0.85rem;
    font-weight: 600;
  }

  p {
    margin: 0;
    color: var(--ms-muted);
    font-size: 0.8rem;
    line-height: 1.4;
  }
}

.map-info-icon {
  display: grid;
  flex-shrink: 0;
  place-items: center;
  width: 28px;
  height: 28px;
  border-radius: 8px;
  background: var(--ms-surface-2);
  color: var(--ms-ink);
  font-size: 0.8rem;
}
</style>
