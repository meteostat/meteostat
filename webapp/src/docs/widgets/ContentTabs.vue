<template>
  <div class="tabs-widget">
    <div ref="list" class="tabs-list" role="tablist" @keydown="onKey">
      <button
        v-for="(tab, i) in tabs"
        :id="`${uid}-tab-${i}`"
        :key="tab.value"
        type="button"
        role="tab"
        class="tabs-tab"
        :class="{ active: i === selected }"
        :aria-selected="i === selected"
        :aria-controls="`${uid}-panel-${i}`"
        :tabindex="i === selected ? 0 : -1"
        @click="select(i)"
      >
        {{ tab.label }}
      </button>
    </div>
    <div
      v-for="(tab, i) in tabs"
      v-show="i === selected"
      :id="`${uid}-panel-${i}`"
      :key="tab.value"
      class="tabs-panel"
      role="tabpanel"
      :aria-labelledby="`${uid}-tab-${i}`"
    >
      <slot :name="`tab-${i}`" />
    </div>
  </div>
</template>

<script lang="ts">
import { reactive } from 'vue';

const STORAGE_KEY = 'docs-tabs';

/**
 * Selection is shared by all tab groups with the same set of values (like Docusaurus' groupId)
 * and remembered across visits. Stored choices are applied after mount, so pre-rendered markup
 * (default tabs) and hydration agree.
 */
const choices = reactive<Record<string, string>>({});
let restored = false;

function restoreChoices() {
  if (restored) return;
  restored = true;
  try {
    Object.assign(choices, JSON.parse(window.localStorage.getItem(STORAGE_KEY) ?? '{}'));
  } catch {
    // Storage unavailable or corrupt: keep defaults
  }
}
</script>

<script setup lang="ts">
import { computed, onMounted, ref, useId } from 'vue';

const props = defineProps<{ tabs: { label: string; value: string; default?: boolean }[] }>();

// SSR-stable ids for the ARIA relationships
const uid = useId();
const list = ref<HTMLElement>();
const group = computed(() =>
  props.tabs
    .map((t) => t.value)
    .sort()
    .join('|')
);

const selected = computed(() => {
  const chosen = props.tabs.findIndex((t) => t.value === choices[group.value]);
  if (chosen >= 0) return chosen;
  const fallback = props.tabs.findIndex((t) => t.default);
  return fallback >= 0 ? fallback : 0;
});

onMounted(restoreChoices);

function select(i: number) {
  choices[group.value] = props.tabs[i].value;
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(choices));
  } catch {
    // ignore
  }
}

function onKey(e: KeyboardEvent) {
  const delta = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
  if (!delta) return;
  e.preventDefault();
  const next = (selected.value + delta + props.tabs.length) % props.tabs.length;
  select(next);
  (list.value?.children[next] as HTMLElement | undefined)?.focus();
}
</script>

<style lang="scss">
@import '~/style/variables';

.tabs-widget {
  margin: 0 0 1.5rem;
  border: 1px solid var(--ms-border);
  border-radius: var(--ms-radius-lg);
  background: #fff;
  box-shadow: var(--ms-shadow-sm);

  .tabs-list {
    display: flex;
    gap: 0.25rem;
    padding: 0.4rem 0.5rem 0;
    // Scrolls sideways when the tabs don't fit; the border is an inset shadow so the active
    // indicator can cover it without overflowing (which made the list scroll vertically)
    overflow-x: auto;
    overflow-y: hidden;
    scrollbar-width: none;
    box-shadow: inset 0 -1px 0 var(--ms-border);
    background: var(--ms-surface);

    &::-webkit-scrollbar {
      display: none;
    }
    border-radius: var(--ms-radius-lg) var(--ms-radius-lg) 0 0;
  }

  .tabs-tab {
    position: relative;
    padding: 0.55rem 0.9rem 0.65rem;
    border: 0;
    background: transparent;
    color: var(--ms-muted);
    font-size: 0.875rem;
    font-weight: 550;
    white-space: nowrap;
    transition: color 0.15s;

    &:hover {
      color: var(--ms-ink);
    }

    &.active {
      color: $primary;

      &::after {
        content: '';
        position: absolute;
        right: 0.6rem;
        bottom: 0;
        left: 0.6rem;
        height: 2px;
        border-radius: 2px;
        background: $primary;
      }
    }

    &:focus-visible {
      outline: 2px solid rgba($primary, 0.5);
      outline-offset: -2px;
      border-radius: 6px;
    }
  }

  .tabs-panel {
    padding: 1.1rem 1.25rem 0.1rem;

    > .segment > :last-child,
    > :last-child {
      margin-bottom: 1.1rem;
    }
  }
}
</style>
