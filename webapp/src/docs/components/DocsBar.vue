<template>
  <div class="subbar docs-bar">
    <div class="subbar-inner">
      <button type="button" class="docs-bar-menu" aria-label="Open documentation menu" @click="emit('menu')">
        <svg
          viewBox="0 0 24 24"
          width="20"
          height="20"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
        >
          <path d="M4 6h16M4 12h16M4 18h16" />
        </svg>
      </button>

      <nav class="subbar-tabs docs-bar-tabs" aria-label="Documentation sections">
        <router-link
          v-for="section in manifest.sections"
          :key="section.id"
          :to="section.route"
          class="subbar-tab"
          :class="{ active: section.id === activeSection }"
          :aria-current="section.id === activeSection ? 'page' : undefined"
        >
          {{ section.label }}
        </router-link>
      </nav>

      <div class="subbar-actions">
        <a
          class="subbar-icon"
          href="https://github.com/meteostat"
          target="_blank"
          rel="noopener noreferrer"
          aria-label="Meteostat on GitHub"
        >
          <icon :icon="['fab', 'github']" />
        </a>
        <button type="button" class="docs-search-trigger" aria-label="Search documentation" @click="emit('search')">
          <svg
            viewBox="0 0 24 24"
            width="16"
            height="16"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
          >
            <circle cx="11" cy="11" r="7" />
            <path d="m20 20-3.5-3.5" />
          </svg>
          <span class="label">Search docs…</span>
          <kbd>{{ shortcut }}</kbd>
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue';
import manifest from 'virtual:content/docs';

defineProps<{ activeSection?: string }>();
const emit = defineEmits<{ menu: []; search: [] }>();

// Platform-specific label, set after mount so pre-rendered markup and hydration agree
const shortcut = ref('Ctrl K');
onMounted(() => {
  if (/Mac|iPhone|iPad/.test(navigator.platform)) shortcut.value = '⌘K';
});
</script>

<style lang="scss">
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

// Shared bar styles: src/style/subbar.scss
.docs-bar {
  &-menu {
    display: grid;
    place-items: center;
    width: 36px;
    height: 36px;
    margin-left: -0.4rem;
    border: 0;
    border-radius: 8px;
    background: transparent;
    color: var(--ms-text);

    &:hover {
      background: var(--ms-surface-2);
    }

    @include media-breakpoint-up(lg) {
      display: none;
    }
  }

  // Pull the first label flush with the logo above (tabs carry their own inner padding)
  &-tabs.subbar-tabs {
    display: none;
    margin-left: -0.7rem;

    @include media-breakpoint-up(md) {
      display: flex;
    }

    svg {
      opacity: 0.6;
    }
  }
}

.docs-search-trigger {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  height: 36px;
  padding: 0 0.5rem 0 0.75rem;
  border: 1px solid var(--ms-border);
  border-radius: 9px;
  background: var(--ms-surface);
  color: var(--ms-subtle);
  font-size: 0.875rem;
  transition: all 0.15s;

  &:hover {
    border-color: var(--ms-border-strong);
    background: #fff;
    color: var(--ms-muted);
  }

  // Icon only below sm: a square button with the icon centered
  @include media-breakpoint-down(sm) {
    justify-content: center;
    width: 36px;
    padding: 0;
  }

  .label {
    display: none;
    min-width: 9rem;
    text-align: left;

    @include media-breakpoint-up(sm) {
      display: inline;
    }
  }

  kbd {
    display: none;
    padding: 0.1rem 0.4rem;
    border: 1px solid var(--ms-border);
    border-radius: 5px;
    background: #fff;
    color: var(--ms-muted);
    font-family: inherit;
    font-size: 0.7rem;
    box-shadow: none;

    @include media-breakpoint-up(sm) {
      display: inline;
    }
  }
}
</style>
