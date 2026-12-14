<template>
  <button
    type="button"
    class="map-locate-button"
    :class="{ failed }"
    :title="failed ? labels.failed : labels.locate"
    :aria-label="labels.locate"
    :aria-busy="locating"
    :disabled="locating"
    @click="locate()"
  >
    <span v-if="locating" class="spinner-border spinner-border-sm" aria-hidden="true" />
    <icon v-else :icon="['fas', 'crosshairs']" />
  </button>
</template>

<script lang="ts">
import { defineComponent, type PropType } from 'vue';

export interface MapLocateLabels {
  locate: string;
  failed: string;
}

/** Button that detects the user's location (emits `locate` with its coordinates) */
export default defineComponent({
  name: 'MapLocate',

  props: {
    labels: {
      type: Object as PropType<MapLocateLabels>,
      required: true
    }
  },

  emits: {
    locate: (lat: number, lon: number) => Number.isFinite(lat) && Number.isFinite(lon)
  },

  data() {
    return {
      locating: false,
      /** The last attempt failed (no permission, position unavailable or timed out) */
      failed: false
    };
  },

  methods: {
    locate() {
      if (!navigator.geolocation) {
        this.failed = true;
        return;
      }
      this.locating = true;
      navigator.geolocation.getCurrentPosition(
        (position) => {
          this.locating = false;
          this.failed = false;
          this.$emit('locate', position.coords.latitude, position.coords.longitude);
        },
        () => {
          this.locating = false;
          this.failed = true;
        },
        { timeout: 15_000, maximumAge: 600_000 }
      );
    }
  }
});
</script>

<style lang="scss" scoped>
// Same look as Leaflet's zoom control and the options button
.map-locate-button {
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

  &:hover:not(:disabled) {
    background-color: #f4f4f4;
  }

  &:disabled {
    cursor: progress;
  }

  &.failed {
    color: var(--ms-muted);
  }

  &:focus-visible {
    outline: 2px solid var(--ms-primary);
    outline-offset: 1px;
  }

  .spinner-border {
    width: 0.85rem;
    height: 0.85rem;
    border-width: 0.15em;
  }
}
</style>
