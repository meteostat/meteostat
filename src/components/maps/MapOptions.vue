<template>
  <div ref="root" class="map-options" @keydown.esc="close(true)">
    <button
      ref="button"
      type="button"
      class="map-options-button"
      :class="{ open }"
      :title="labels.options"
      :aria-label="labels.options"
      aria-haspopup="dialog"
      :aria-expanded="open"
      :aria-controls="open ? panelId : undefined"
      @click="toggle()"
    >
      <icon :icon="['fas', 'sliders']" />
    </button>

    <div v-if="open" :id="panelId" class="map-options-panel" role="dialog" :aria-label="labels.options">
      <fieldset v-if="layers.length" class="map-options-layers">
        <legend class="map-options-label">{{ labels.layers }}</legend>
        <div v-for="layer in layers" :key="layer.id" class="form-check">
          <input
            :id="`${panelId}-layer-${layer.id}`"
            class="form-check-input"
            type="checkbox"
            :checked="active.includes(layer.id)"
            :aria-describedby="layer.note ? `${panelId}-layer-${layer.id}-note` : undefined"
            @change="toggleLayer(layer.id, ($event.target as HTMLInputElement).checked)"
          />
          <label class="form-check-label" :for="`${panelId}-layer-${layer.id}`">{{ layer.label }}</label>
          <small v-if="layer.note" :id="`${panelId}-layer-${layer.id}-note`" class="map-options-note">
            {{ layer.note }}
          </small>
        </div>
      </fieldset>

      <label :for="`${panelId}-density`" class="map-options-label">{{ labels.density }}</label>
      <input
        :id="`${panelId}-density`"
        class="form-range"
        type="range"
        min="0"
        :max="levels - 1"
        step="1"
        :value="density"
        :aria-valuetext="valueText"
        @input="$emit('update:density', Number(($event.target as HTMLInputElement).value))"
      />
      <div class="map-options-scale" aria-hidden="true">
        <span>{{ labels.fewer }}</span>
        <span>{{ labels.more }}</span>
      </div>

      <div class="form-check map-options-decimals">
        <input
          :id="`${panelId}-decimals`"
          class="form-check-input"
          type="checkbox"
          :checked="decimals"
          @change="$emit('update:decimals', ($event.target as HTMLInputElement).checked)"
        />
        <label class="form-check-label" :for="`${panelId}-decimals`">{{ labels.decimals }}</label>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, type PropType } from 'vue';

export interface MapOptionsLabels {
  options: string;
  layers: string;
  density: string;
  fewer: string;
  more: string;
  decimals: string;
}

/** A map layer that can be switched on and off */
export interface MapLayerOption {
  id: string;
  label: string;
  /** E.g. the time of the image shown, or its coverage */
  note?: string;
}

let instances = 0;

/** Map display options (layers, station density, decimals), opened from a button under the zoom control */
export default defineComponent({
  name: 'MapOptions',

  props: {
    /** Station density level, 0 (fewer) … levels - 1 (more) */
    density: {
      type: Number,
      required: true
    },
    levels: {
      type: Number,
      required: true
    },
    /** Values with decimals (temperature and wind, as in the station details) */
    decimals: {
      type: Boolean,
      default: false
    },
    labels: {
      type: Object as PropType<MapOptionsLabels>,
      required: true
    },
    /** Layers that can be switched on and off */
    layers: {
      type: Array as PropType<MapLayerOption[]>,
      default: () => []
    },
    /** IDs of the layers that are on */
    active: {
      type: Array as PropType<string[]>,
      default: () => []
    }
  },

  emits: ['update:density', 'update:active', 'update:decimals'],

  data() {
    return {
      open: false,
      panelId: `map-options-${++instances}`
    };
  },

  computed: {
    valueText(): string {
      return `${this.density + 1} / ${this.levels}`;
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
      this.open = true;
      document.addEventListener('pointerdown', this.onOutside);
      this.$nextTick(() =>
        (this.$refs.root as HTMLElement).querySelector<HTMLElement>('.map-options-panel input')?.focus()
      );
    },

    toggleLayer(id: string, on: boolean) {
      const active = on ? [...this.active, id] : this.active.filter((item) => item !== id);
      // In the order of the layers
      this.$emit(
        'update:active',
        this.layers.map((layer) => layer.id).filter((item) => active.includes(item))
      );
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
.map-options {
  position: relative;
}

// Same look as Leaflet's zoom control
.map-options-button {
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

  &:hover,
  &.open {
    background-color: #f4f4f4;
  }

  &:focus-visible {
    outline: 2px solid var(--ms-primary);
    outline-offset: 1px;
  }
}

.map-options-panel {
  position: absolute;
  top: 0;
  right: calc(100% + 0.5rem);
  width: 220px;
  padding: 0.7rem 0.85rem 0.55rem;
  border: 1px solid var(--ms-border);
  border-radius: var(--ms-radius-lg);
  background: #fff;
  box-shadow:
    0 12px 32px -8px rgba(15, 27, 45, 0.22),
    0 4px 8px -4px rgba(15, 27, 45, 0.08);
}

.map-options-label {
  display: block;
  margin-bottom: 0.35rem;
  color: var(--ms-ink);
  font-size: 0.85rem;
  font-weight: 600;
}

.map-options-layers {
  margin: 0 0 0.7rem;
  padding: 0 0 0.6rem;
  border: 0;
  border-bottom: 1px solid var(--ms-border);

  .form-check {
    margin-bottom: 0.2rem;
    font-size: 0.85rem;
  }
}

.map-options-note {
  display: block;
  color: var(--ms-subtle);
  font-size: 0.7rem;
  line-height: 1.3;
}

.map-options-scale {
  display: flex;
  justify-content: space-between;
  color: var(--ms-subtle);
  font-size: 0.7rem;
}

.map-options-decimals {
  margin: 0.6rem 0 0.15rem;
  padding-top: 0.6rem;
  border-top: 1px solid var(--ms-border);
  font-size: 0.85rem;
}
</style>
