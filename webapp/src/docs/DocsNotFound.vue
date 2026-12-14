<template>
  <div class="docs-404">
    <div class="docs-404-code">404</div>
    <h1>This page doesn’t exist</h1>
    <p>
      The page may have moved when the documentation came to meteostat.net. Try searching, or start from one of the
      sections below.
    </p>
    <button type="button" class="docs-404-search" @click="openSearch">
      <svg
        viewBox="0 0 24 24"
        width="16"
        height="16"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        aria-hidden="true"
      >
        <circle cx="11" cy="11" r="7" />
        <path d="m20 20-3.5-3.5" />
      </svg>
      Search the docs
    </button>
    <div class="docs-404-links">
      <router-link v-for="s in manifest.sections" :key="s.id" :to="s.route">{{ s.label }}</router-link>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useRoute } from 'vue-router';
import manifest from 'virtual:content/docs';
import { useContentHead } from './head';
import { OPEN_SEARCH } from './components/search';

const route = useRoute();
const openSearch = () => window.dispatchEvent(new Event(OPEN_SEARCH));

useContentHead(
  computed(() => ({ title: 'Page not found | Documentation | Meteostat', path: route.path, noindex: true }))
);
</script>

<style lang="scss">
@import '~/style/variables';

.docs-404 {
  max-width: 560px;
  margin: 0 auto;
  padding: 5rem 1.5rem 6rem;
  text-align: center;

  &-code {
    display: inline-block;
    margin-bottom: 1rem;
    padding: 0.25rem 0.8rem;
    border-radius: 999px;
    background: rgba($primary, 0.08);
    color: $primary;
    font-size: 0.8rem;
    font-weight: 700;
    letter-spacing: 0.08em;
  }

  h1 {
    color: var(--ms-ink);
    font-size: 2rem;
    font-weight: 700;
    letter-spacing: -0.02em;
  }

  p {
    margin: 0.75rem 0 1.75rem;
    color: var(--ms-muted);
  }

  &-search {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.6rem 1.1rem;
    border: 0;
    border-radius: 10px;
    background: $primary;
    color: #fff;
    font-weight: 600;
    box-shadow: 0 6px 16px -6px rgba($primary, 0.6);

    &:hover {
      background: darken($primary, 6%);
    }
  }

  &-links {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 0.5rem;
    margin-top: 2rem;

    a {
      padding: 0.35rem 0.85rem;
      border: 1px solid var(--ms-border);
      border-radius: 999px;
      color: var(--ms-text);
      font-size: 0.875rem;

      &:hover {
        border-color: $primary;
        color: $primary;
      }
    }
  }
}
</style>
