<template>
  <div ref="root" class="map-picker" @keydown.esc="close(true)">
    <!-- Options open above the button -->
    <ul
      v-if="open"
      :id="listId"
      ref="list"
      class="map-picker-list"
      role="listbox"
      :aria-label="label"
      tabindex="-1"
      @keydown.down.prevent="move(1)"
      @keydown.up.prevent="move(-1)"
    >
      <li
        v-for="item in options"
        :key="item.id"
        role="option"
        class="map-picker-option"
        :class="{ active: item.id === modelValue, disabled: item.disabled }"
        :aria-selected="item.id === modelValue"
        :aria-disabled="item.disabled || undefined"
        :title="item.title"
        :tabindex="item.disabled ? -1 : 0"
        @click="select(item)"
        @keydown.enter.prevent="select(item)"
        @keydown.space.prevent="select(item)"
      >
        <span class="map-picker-icon">
          <icon :icon="['fas', item.icon]" />
        </span>
        {{ item.label }}
        <span v-if="item.badge" class="map-picker-badge">{{ item.badge }}</span>
        <icon v-else-if="item.id === modelValue" :icon="['fas', 'check']" class="map-picker-check" />
      </li>
    </ul>

    <button
      type="button"
      class="map-picker-button"
      :class="{ open, 'icon-only': iconOnly }"
      :aria-label="`${label}: ${current.label}`"
      aria-haspopup="listbox"
      :aria-expanded="open"
      :aria-controls="open ? listId : undefined"
      @click="toggle()"
    >
      <span class="map-picker-icon">
        <icon :icon="['fas', current.icon]" />
      </span>
      <span class="map-picker-text">
        <small>{{ label }}</small>
        <!-- Truncated if the button is narrower: the tooltip shows the whole name -->
        <span
          class="map-picker-value"
          :title="current.label"
        >{{ current.label }}</span>
      </span>
      <icon :icon="['fas', 'chevron-up']" class="map-picker-chevron" />
    </button>
  </div>
</template>

<script lang="ts">
import { defineComponent, type PropType } from 'vue';

export interface MapPickerOption {
  id: string;
  label: string;
  /** FontAwesome icon (registered in app.ts) */
  icon: string;
  disabled?: boolean;
  /** Short note instead of the check mark, e.g. "Soon" */
  badge?: string;
  /** Tooltip */
  title?: string;
}

let instances = 0;

/** Map option selection: a button with the current option that opens the list above it */
export default defineComponent({
  name: 'MapPicker',

  props: {
    options: {
      type: Array as PropType<MapPickerOption[]>,
      required: true
    },
    modelValue: {
      type: String,
      required: true
    },
    /** What is selected, e.g. "Parameter" */
    label: {
      type: String,
      required: true
    },
    /** Small screens: only the icon of the selected option (the list shows the names) */
    iconOnly: {
      type: Boolean,
      default: false
    }
  },

  emits: ['update:modelValue'],

  data() {
    return {
      open: false,
      listId: `map-picker-${++instances}`
    };
  },

  computed: {
    current(): MapPickerOption {
      return this.options.find((item) => item.id === this.modelValue) ?? this.options[0];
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
      // Focus the selected option, so the arrow keys work right away
      this.$nextTick(() => {
        const list = this.$refs.list as HTMLElement | undefined;
        ((list?.querySelector('.active') as HTMLElement | null) ?? list)?.focus();
      });
    },

    close(restoreFocus = false) {
      if (!this.open) return;
      this.open = false;
      document.removeEventListener('pointerdown', this.onOutside);
      if (restoreFocus) (this.$refs.root as HTMLElement).querySelector('button')?.focus();
    },

    select(item: MapPickerOption) {
      if (item.disabled) return;
      this.$emit('update:modelValue', item.id);
      this.close(true);
    },

    /** Focus the next/previous option that can be selected */
    move(direction: number) {
      const options = Array.from(
        (this.$refs.list as HTMLElement).querySelectorAll<HTMLElement>('[role="option"]:not([aria-disabled])')
      );
      const index = options.indexOf(document.activeElement as HTMLElement);
      options[(index + direction + options.length) % options.length]?.focus();
    },

    onOutside(event: Event) {
      if (!(this.$refs.root as HTMLElement).contains(event.target as Node)) this.close();
    }
  }
});
</script>

<style lang="scss" scoped>
.map-picker {
  position: relative;
  min-width: 0;
}

.map-picker-button {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  max-width: 100%;
  height: 48px;
  padding: 0 0.85rem 0 0.4rem;
  border: 1px solid var(--ms-border);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.96);
  box-shadow: var(--ms-shadow);
  color: var(--ms-ink);
  text-align: left;
  backdrop-filter: blur(8px);
  transition: border-color 0.15s;

  &:hover {
    border-color: var(--ms-border-strong);
  }

  &:focus-visible {
    outline: 2px solid var(--ms-primary);
    outline-offset: 2px;
  }

  .map-picker-icon {
    background: var(--ms-ink);
    color: #fff;
  }
}

.map-picker-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  overflow: hidden;
  font-size: 0.9rem;
  font-weight: 600;
  line-height: 1.15;
  text-overflow: ellipsis;
  white-space: nowrap;

  small,
  .map-picker-value {
    overflow: hidden;
    text-overflow: ellipsis;
  }

  small {
    color: var(--ms-subtle);
    font-size: 0.65rem;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
  }
}

.map-picker-chevron {
  flex-shrink: 0;
  margin-left: auto;
  padding-left: 0.15rem;
  color: var(--ms-subtle);
  font-size: 0.7rem;
  transition: transform 0.15s;

  .open & {
    transform: rotate(180deg);
  }
}

.map-picker-icon {
  display: grid;
  flex-shrink: 0;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--ms-surface-2);
  color: var(--ms-muted);
  font-size: 0.95rem;
}

.map-picker-list {
  position: absolute;
  bottom: calc(100% + 0.5rem);
  left: 0;
  z-index: 1;
  min-width: 240px;
  max-height: min(420px, 60vh);
  margin: 0;
  padding: 0.35rem;
  overflow-y: auto;
  border: 1px solid var(--ms-border);
  border-radius: var(--ms-radius-lg);
  background: #fff;
  box-shadow:
    0 12px 32px -8px rgba(15, 27, 45, 0.22),
    0 4px 8px -4px rgba(15, 27, 45, 0.08);
  list-style: none;

  &:focus {
    outline: none;
  }
}

.map-picker-option {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  padding: 0.35rem 0.6rem 0.35rem 0.35rem;
  border-radius: 10px;
  color: var(--ms-text);
  font-size: 0.9rem;
  font-weight: 500;
  white-space: nowrap;
  cursor: pointer;

  .map-picker-icon {
    width: 32px;
    height: 32px;
    font-size: 0.85rem;
  }

  &:hover:not(.disabled),
  &:focus {
    background: var(--ms-surface-2);
    color: var(--ms-ink);
    outline: none;
  }

  &.active {
    color: var(--ms-ink);
    font-weight: 600;

    .map-picker-icon {
      background: var(--ms-ink);
      color: #fff;
    }
  }

  &.disabled {
    color: var(--ms-subtle);
    cursor: not-allowed;

    .map-picker-icon {
      opacity: 0.6;
    }
  }
}

.map-picker-check,
.map-picker-badge {
  margin-left: auto;
}

.map-picker-check {
  padding-left: 1rem;
  color: var(--ms-primary);
  font-size: 0.8rem;
}

.map-picker-badge {
  margin-left: auto;
  padding: 0.1rem 0.35rem;
  border-radius: 4px;
  background: var(--ms-surface-2);
  color: var(--ms-muted);
  font-size: 0.65rem;
  font-weight: 600;
  letter-spacing: 0.03em;
  text-transform: uppercase;
}

/* Small screens: compact button without the caption and chevron */
@media (max-width: 767.98px) {
  .map-picker-button {
    gap: 0.45rem;
    height: 40px;
    padding: 0 0.75rem 0 0.25rem;

    .map-picker-icon {
      width: 30px;
      height: 30px;
      font-size: 0.8rem;
    }

    &.icon-only {
      // A circle: min/max win over a width set by the page layout
      flex: none;
      min-width: 40px;
      max-width: 40px;
      padding: 0;
      justify-content: center;

      .map-picker-text {
        display: none;
      }
    }
  }

  .map-picker-text {
    font-size: 0.85rem;

    small {
      display: none;
    }
  }

  .map-picker-chevron {
    display: none;
  }
}
</style>
