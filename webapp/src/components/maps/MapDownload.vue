<template>
  <button
    type="button"
    class="map-download-button"
    :class="{ failed }"
    :title="failed ? labels.failed : labels.download"
    :aria-label="labels.download"
    :aria-busy="saving"
    :disabled="saving"
    @click="download()"
  >
    <span v-if="saving" class="spinner-border spinner-border-sm" aria-hidden="true" />
    <icon v-else :icon="['fas', 'download']" />
  </button>
</template>

<script lang="ts">
import { defineComponent, type PropType } from 'vue';

export interface MapDownloadLabels {
  download: string;
  failed: string;
}

/** Button that saves an image of the map (made by `capture`) as a PNG file */
export default defineComponent({
  name: 'MapDownload',

  props: {
    labels: {
      type: Object as PropType<MapDownloadLabels>,
      required: true
    },
    /** Renders the image */
    capture: {
      type: Function as PropType<() => Promise<Blob>>,
      required: true
    },
    /** Name of the file, without extension */
    filename: {
      type: String,
      required: true
    }
  },

  data() {
    return {
      saving: false,
      /** The last attempt failed (e.g. a tile server didn't allow embedding its images) */
      failed: false
    };
  },

  methods: {
    async download() {
      this.saving = true;
      try {
        const blob = await this.capture();
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `${this.filename}.png`;
        link.click();
        // Some browsers start the download only after the click event
        setTimeout(() => URL.revokeObjectURL(url), 10_000);
        this.failed = false;
      } catch (error) {
        console.error(error);
        this.failed = true;
      } finally {
        this.saving = false;
      }
    }
  }
});
</script>

<style lang="scss" scoped>
// Same look as Leaflet's zoom control and the other map buttons
.map-download-button {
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
