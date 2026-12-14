<template>
  <DocsNotFound v-if="!meta" />
  <div v-else class="doc-page">
    <article class="doc-article">
      <DocsBreadcrumbs :crumbs="meta.breadcrumbs" :current="meta.heading" />

      <header class="doc-header">
        <h1>{{ meta.heading }}</h1>
      </header>

      <DocsToc v-if="page && page.toc.length > 1" :items="page.toc" variant="inline" />

      <DocContent v-if="page" :segments="page.segments" />
      <div v-else class="doc-skeleton" aria-hidden="true">
        <span v-for="w in [92, 100, 76, 0, 88, 95, 60]" :key="w" :style="{ width: `${w}%` }" :class="{ gap: !w }" />
      </div>

      <!-- All screen sizes; on xl and up, the rail has a second ad -->
      <DocsAd v-if="page" placement="article" />

      <footer v-if="page" class="doc-footer">
        <a v-if="meta.editUrl" :href="meta.editUrl" target="_blank" rel="noopener noreferrer" class="doc-footer-link">
          <svg
            viewBox="0 0 24 24"
            width="15"
            height="15"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="M12 20h9" />
            <path d="M16.5 3.5a2.1 2.1 0 1 1 3 3L7 19l-4 1 1-4z" />
          </svg>
          Edit this page
        </a>
        <a :href="`${meta.route}.md`" class="doc-footer-link" target="_blank" rel="noopener">
          <svg
            viewBox="0 0 24 24"
            width="15"
            height="15"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z" />
            <path d="M14 3v5h5M9 15l2 2 4-4" />
          </svg>
          View as Markdown
        </a>
      </footer>

      <DocsPager :prev="meta.prev" :next="meta.next" />
    </article>

    <aside class="doc-aside" aria-label="On this page">
      <div class="doc-aside-inner">
        <DocsToc v-if="page && page.toc.length" :items="page.toc" variant="rail" />
        <DocsAd placement="rail" />
      </div>
    </aside>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue';
import { useRoute } from 'vue-router';
import { safeDecode } from '~/utils/url';
import manifest from 'virtual:content/docs';
import type { PageModule } from '@content/types.ts';
import { cachedPage, loadPage } from './pages';
import { useContentHead } from './head';
import { CONTENT_READY } from '~/utils/scroll';
import DocContent from './components/DocContent.vue';
import DocsBreadcrumbs from './components/DocsBreadcrumbs.vue';
import DocsToc from './components/DocsToc.vue';
import DocsPager from './components/DocsPager.vue';
import DocsAd from './components/DocsAd.vue';
import DocsNotFound from './DocsNotFound.vue';

const route = useRoute();
const path = computed(() => safeDecode(route.path).replace(/\/+$/, ''));
const meta = computed(() => manifest.docs[path.value]);
// Preloaded pages (SSG render, hydration, revisits) are available synchronously
const page = ref<PageModule | null>(meta.value ? cachedPage(meta.value.file) : null);

watch(
  () => meta.value?.file,
  async (file) => {
    page.value = file ? cachedPage(file) : null;
    if (!file || page.value) {
      await nextTick();
      if (!import.meta.env.SSR) window.dispatchEvent(new Event(CONTENT_READY));
      return;
    }
    const loaded = await loadPage(file);
    if (meta.value?.file !== file) return; // navigated away meanwhile
    page.value = loaded;
    await nextTick();
    window.dispatchEvent(new Event(CONTENT_READY));
  },
  { immediate: !page.value }
);

onMounted(() => {
  if (page.value) window.dispatchEvent(new Event(CONTENT_READY));
});

useContentHead(
  computed(() =>
    meta.value
      ? {
          // The landing page is titled "Documentation" itself
          title:
            meta.value.route === '/docs'
              ? `${meta.value.title} | Meteostat`
              : `${meta.value.title} | Documentation | Meteostat`,
          description: meta.value.description,
          path: meta.value.route,
          breadcrumbs: meta.value.breadcrumbs,
          heading: meta.value.heading
        }
      : null
  )
);
</script>

<style lang="scss">
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

.doc-page {
  display: flex;
  justify-content: center;
  gap: 3rem;
  padding: 2rem 1.25rem 4rem;

  @include media-breakpoint-up(md) {
    padding: 2.5rem 2.5rem 5rem;
  }

  @include media-breakpoint-up(xl) {
    padding-right: 1.5rem;
  }
}

.doc-article {
  width: 100%;
  max-width: 780px;
  min-width: 0;
}

.doc-header {
  margin-bottom: 1.75rem;

  h1 {
    margin: 0;
    color: var(--ms-ink);
    font-size: clamp(1.85rem, 3.4vw, 2.4rem);
    font-weight: 700;
    letter-spacing: -0.025em;
    line-height: 1.15;
  }
}

.doc-aside {
  display: none;
  width: 236px;
  flex: none;

  @include media-breakpoint-up(xl) {
    display: block;
  }

  &-inner {
    position: sticky;
    top: calc(var(--docs-bar-height) + 2.5rem);
    max-height: calc(100vh - var(--docs-bar-height) - 3.5rem);
    overflow-y: auto;
    scrollbar-width: none;
  }
}

.doc-footer {
  display: flex;
  flex-wrap: wrap;
  gap: 1.25rem;
  margin-top: 3rem;
  padding-top: 1.25rem;
  border-top: 1px solid var(--ms-border);

  &-link {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    color: var(--ms-muted);
    font-size: 0.85rem;
    font-weight: 500;

    &:hover {
      color: $primary;
    }
  }
}

.doc-skeleton {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;

  span {
    height: 0.9rem;
    border-radius: 4px;
    background: linear-gradient(90deg, var(--ms-surface) 25%, var(--ms-surface-2) 50%, var(--ms-surface) 75%) 0 0 / 200%
      100%;
    animation: shimmer 1.2s infinite;

    &.gap {
      height: 0.5rem;
      background: none;
    }
  }
}

@keyframes shimmer {
  to {
    background-position: -200% 0;
  }
}
</style>
