<template>
  <button
    v-if="supported"
    type="button"
    class="map-fullscreen-button"
    :title="active ? labels.exit : labels.enter"
    :aria-label="active ? labels.exit : labels.enter"
    :aria-pressed="active"
    @click="toggle()"
  >
    <icon :icon="['fas', active ? 'compress' : 'expand']" />
  </button>
</template>

<script lang="ts">
import { defineComponent, type PropType } from 'vue';

export interface MapFullscreenLabels {
  enter: string;
  exit: string;
}

/** Button that shows an element (the map stage) in fullscreen; emits `change` when that state changes */
export default defineComponent({
  name: 'MapFullscreen',

  props: {
    labels: {
      type: Object as PropType<MapFullscreenLabels>,
      required: true
    },
    /** The element to show in fullscreen */
    target: {
      type: Function as PropType<() => HTMLElement | null | undefined>,
      required: true
    }
  },

  emits: {
    change: (active: boolean) => typeof active === 'boolean'
  },

  data() {
    return {
      // Known only in the browser (e.g. not supported on iPhones)
      supported: false,
      active: false
    };
  },

  mounted() {
    this.supported = document.fullscreenEnabled === true;
    document.addEventListener('fullscreenchange', this.onChange);
  },

  beforeUnmount() {
    document.removeEventListener('fullscreenchange', this.onChange);
    if (this.active) document.exitFullscreen().catch(() => undefined);
  },

  methods: {
    toggle() {
      if (document.fullscreenElement) {
        document.exitFullscreen().catch(() => undefined);
      } else {
        this.target()
          ?.requestFullscreen()
          .catch(() => undefined);
      }
    },

    onChange() {
      const active = document.fullscreenElement != null && document.fullscreenElement === this.target();
      if (active === this.active) return;
      this.active = active;
      this.$emit('change', active);
    }
  }
});
</script>

<style lang="scss" scoped>
// Same look as Leaflet's zoom control and the other map buttons
.map-fullscreen-button {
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
  font-size: 0.85rem;

  &:hover {
    background-color: #f4f4f4;
  }

  &:focus-visible {
    outline: 2px solid var(--ms-primary);
    outline-offset: 1px;
  }
}
</style>
