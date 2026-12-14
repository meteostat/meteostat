<template>
  <nav class="docs-nav" :aria-label="section.label">
    <p class="docs-nav-title">
      {{ section.label }}
      <span
        v-if="section.version"
        class="docs-nav-version"
        :title="`Documents version ${section.version}`"
      >
        v{{ section.version }}
      </span>
    </p>
    <SidebarTree :items="section.items" :active="active" :depth="0" />
  </nav>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useRoute } from 'vue-router';
import type { Section } from '@content/types.ts';
import SidebarTree from './SidebarTree.vue';

defineProps<{ section: Section }>();
const route = useRoute();
const active = computed(() => route.path.replace(/\/+$/, ''));
</script>

<style lang="scss">
@import '~/style/variables';

.docs-nav {
  padding: 1.5rem 1rem 3rem 1.25rem;
  font-size: 0.875rem;

  &-title {
    margin: 0 0 0.6rem 0.6rem;
    color: var(--ms-ink);
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
  }

  &-version {
    margin-left: 0.4rem;
    padding: 0.1rem 0.45rem;
    border: 1px solid var(--ms-border);
    border-radius: 999px;
    color: var(--ms-subtle);
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0;
    text-transform: none;
    vertical-align: 1px;
    font-variant-numeric: tabular-nums;
  }

  ul {
    margin: 0;
    padding: 0;
    list-style: none;
  }

  ul ul {
    position: relative;
    margin: 0.1rem 0 0.35rem 0.9rem;
    padding-left: 0.5rem;
    border-left: 1px solid var(--ms-border);
  }

  .nav-row {
    display: flex;
    align-items: center;
    border-radius: 7px;
    transition: background 0.12s;

    &:hover {
      background: var(--ms-surface-2);
    }

    &.active {
      background: rgba(var(--ms-primary-rgb), 0.08);

      .nav-link-label {
        color: $primary;
        font-weight: 600;
      }
    }
  }

  .nav-link-label {
    display: flex;
    flex: 1;
    align-items: center;
    gap: 0.35rem;
    min-width: 0;
    padding: 0.36rem 0.6rem;
    color: var(--ms-text);
    line-height: 1.4;
    background: none;
    border: 0;
    text-align: left;
  }

  .nav-toggle {
    display: grid;
    place-items: center;
    width: 28px;
    height: 28px;
    flex: none;
    margin-right: 0.15rem;
    border: 0;
    border-radius: 6px;
    background: transparent;
    color: var(--ms-subtle);

    &:hover {
      background: var(--ms-border);
      color: var(--ms-ink);
    }

    svg {
      transition: transform 0.15s;
    }

    &.open svg {
      transform: rotate(90deg);
    }
  }

  .nav-external {
    opacity: 0.5;
  }
}
</style>
