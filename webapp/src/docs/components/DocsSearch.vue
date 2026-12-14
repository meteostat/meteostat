<template>
  <Teleport to="body">
    <Transition name="search">
      <div
        v-if="open"
        class="docs-search"
        role="dialog"
        aria-modal="true"
        aria-label="Search documentation"
        @keydown="onKey"
      >
        <div class="docs-search-backdrop" @click="close" />
        <div class="docs-search-panel">
          <div class="docs-search-input">
            <svg
              viewBox="0 0 24 24"
              width="20"
              height="20"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              aria-hidden="true"
            >
              <circle cx="11" cy="11" r="7" />
              <path d="m20 20-3.5-3.5" />
            </svg>
            <input
              ref="input"
              v-model="query"
              type="search"
              placeholder="Search the documentation…"
              aria-label="Search"
              autocomplete="off"
              spellcheck="false"
              aria-controls="docs-search-results"
              :aria-activedescendant="flat[active] ? `result-${active}` : undefined"
            />
            <kbd @click="close">Esc</kbd>
          </div>

          <div id="docs-search-results" ref="list" class="docs-search-results" role="listbox">
            <div v-if="loading" class="docs-search-state">Loading search index…</div>
            <div v-else-if="!query.trim()" class="docs-search-state">
              <p class="docs-search-hint">Popular</p>
              <div class="docs-search-chips">
                <router-link v-for="p in popular" :key="p.to" :to="p.to" @click="close">{{ p.label }}</router-link>
              </div>
            </div>
            <div v-else-if="!flat.length" class="docs-search-state">
              No results for “<strong>{{ query }}</strong
              >”. Try fewer or different keywords.
            </div>
            <template v-else>
              <div v-for="group in groups" :key="group.label" class="docs-search-group">
                <p class="docs-search-group-title">
                  {{ group.label }}
                </p>
                <router-link
                  v-for="hit in group.hits"
                  :id="`result-${hit.index}`"
                  :key="hit.id"
                  :to="hit.url"
                  class="docs-search-hit"
                  :class="{ active: hit.index === active }"
                  role="option"
                  :aria-selected="hit.index === active"
                  @mousemove="active = hit.index"
                  @click="pick(hit)"
                >
                  <span class="hit-icon" aria-hidden="true">{{ hit.url.includes('#') ? '#' : '' }}</span>
                  <span class="hit-body">
                    <span class="hit-title" v-html="highlight(hit.title)" />
                    <span class="hit-path">{{ hit.title === hit.page ? hit.path : `${hit.path} › ${hit.title}` }}</span>
                    <span v-if="hit.excerpt" class="hit-excerpt" v-html="highlight(hit.excerpt)" />
                  </span>
                  <svg
                    class="hit-enter"
                    viewBox="0 0 24 24"
                    width="16"
                    height="16"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M9 10 4 15l5 5" />
                    <path d="M20 4v7a4 4 0 0 1-4 4H4" />
                  </svg>
                </router-link>
              </div>
            </template>
          </div>

          <div class="docs-search-footer">
            <span><kbd>↑</kbd><kbd>↓</kbd> to navigate</span>
            <span><kbd>↵</kbd> to open</span>
            <span><kbd>esc</kbd> to close</span>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue';
import { useRouter } from 'vue-router';
import type MiniSearch from 'minisearch';
import manifest from 'virtual:content/docs';
import { SEARCH_BOOST, SEARCH_FIELDS, SEARCH_STORE_FIELDS } from '@content/types.ts';

interface Hit {
  id: string;
  url: string;
  title: string;
  page: string;
  path: string;
  excerpt: string;
  terms: string[];
  index: number;
}

const open = defineModel<boolean>('open', { required: true });
const router = useRouter();
const input = ref<HTMLInputElement>();
const list = ref<HTMLElement>();
const query = ref('');
const active = ref(0);
const loading = ref(false);
let index: MiniSearch | null = null;

const popular = [
  { label: 'Installation', to: '/docs/python#-installation' },
  { label: 'Hourly data', to: '/docs/python/timeseries/hourly' },
  { label: 'Interpolation', to: '/docs/python/interpolation' },
  { label: 'Bulk data', to: '/docs/data/bulk' },
  { label: 'Parameters', to: '/docs/parameters' },
  { label: 'License', to: '/docs/license' }
];

async function ensureIndex() {
  if (index) return;
  loading.value = true;
  const [{ default: MiniSearchClass }, json] = await Promise.all([
    import('minisearch'),
    fetch(manifest.searchIndexUrl).then((r) => r.text())
  ]);
  index = MiniSearchClass.loadJSON(json, { fields: SEARCH_FIELDS, storeFields: SEARCH_STORE_FIELDS });
  loading.value = false;
}

watch(open, async (isOpen) => {
  document.documentElement.style.overflow = isOpen ? 'hidden' : '';
  if (!isOpen) return;
  active.value = 0;
  await nextTick();
  input.value?.focus();
  input.value?.select();
  await ensureIndex();
});

const results = computed<Hit[]>(() => {
  const q = query.value.trim();
  if (!q || !index || loading.value) return [];
  return index
    .search(q, {
      prefix: true,
      fuzzy: (term) => (term.length > 4 ? 0.2 : false),
      boost: SEARCH_BOOST,
      combineWith: 'AND'
    })
    .slice(0, 30)
    .map((r) => ({ ...(r as any), terms: r.terms, index: 0 }));
});

/**
 * Results grouped by docs section (Python, Datasets, Cookbook, …) in rank order. At most three
 * sections per page, so one long page can't flood the list.
 */
const groups = computed(() => {
  const perPage = new Map<string, number>();
  const bySection = new Map<string, Hit[]>();
  let total = 0;
  for (const hit of results.value) {
    const n = perPage.get(hit.page) ?? 0;
    perPage.set(hit.page, n + 1);
    if (n >= 3 || total >= 12) continue;
    const section = hit.path.split(' › ')[0];
    bySection.set(section, [...(bySection.get(section) ?? []), hit]);
    total++;
  }
  let i = 0;
  const out = [...bySection.entries()].map(([label, hits]) => ({ label, hits }));
  for (const g of out) for (const h of g.hits) h.index = i++;
  return out;
});

const flat = computed(() => groups.value.flatMap((g) => g.hits));

watch(query, () => (active.value = 0));

const ESC: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' };
function highlight(text: string): string {
  const escaped = text.replace(/[&<>"]/g, (c) => ESC[c]);
  const terms = query.value
    .trim()
    .split(/\s+/)
    .filter((t) => t.length > 1)
    .map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
  if (!terms.length) return escaped;
  return escaped.replace(new RegExp(`(${terms.join('|')})`, 'gi'), '<mark>$1</mark>');
}

function close() {
  open.value = false;
}

function pick(hit: Hit) {
  window._paq?.push(['trackSiteSearch', query.value, 'docs', results.value.length]);
  close();
  void hit;
}

function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') {
    e.preventDefault();
    close();
  } else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
    e.preventDefault();
    if (!flat.value.length) return;
    active.value = (active.value + (e.key === 'ArrowDown' ? 1 : -1) + flat.value.length) % flat.value.length;
    nextTick(() => list.value?.querySelector('.docs-search-hit.active')?.scrollIntoView({ block: 'nearest' }));
  } else if (e.key === 'Enter') {
    const hit = flat.value[active.value];
    if (!hit) return;
    e.preventDefault();
    pick(hit);
    router.push(hit.url);
  }
}
</script>

<style lang="scss">
@import '~/style/variables';

.docs-search {
  position: fixed;
  inset: 0;
  z-index: 1080;
  display: flex;
  justify-content: center;
  padding: 10vh 1rem 1rem;

  &-backdrop {
    position: absolute;
    inset: 0;
    background: rgba(15, 27, 45, 0.45);
    backdrop-filter: blur(4px);
  }

  &-panel {
    position: relative;
    display: flex;
    flex-direction: column;
    width: 100%;
    max-width: 640px;
    max-height: min(640px, 80vh);
    overflow: hidden;
    border: 1px solid var(--ms-border);
    border-radius: 16px;
    background: #fff;
    box-shadow: 0 30px 80px -20px rgba(15, 27, 45, 0.5);
  }

  &-input {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0 1rem 0 1.15rem;
    border-bottom: 1px solid var(--ms-border);
    color: $primary;

    input {
      flex: 1;
      height: 58px;
      border: 0;
      outline: 0;
      background: transparent;
      color: var(--ms-ink);
      font-size: 1.05rem;

      &::-webkit-search-cancel-button {
        display: none;
      }
    }
  }

  kbd {
    padding: 0.15rem 0.4rem;
    border: 1px solid var(--ms-border);
    border-radius: 5px;
    background: var(--ms-surface);
    color: var(--ms-muted);
    font-family: inherit;
    font-size: 0.7rem;
    box-shadow: 0 1px 0 var(--ms-border);
    cursor: pointer;
  }

  &-results {
    flex: 1;
    overflow-y: auto;
    padding: 0.5rem;
    overscroll-behavior: contain;
  }

  &-state {
    padding: 1.5rem 1rem;
    color: var(--ms-muted);
    font-size: 0.9rem;
    text-align: center;
  }

  &-hint {
    margin: 0 0 0.75rem;
    color: var(--ms-subtle);
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
  }

  &-chips {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 0.4rem;

    a {
      padding: 0.35rem 0.8rem;
      border: 1px solid var(--ms-border);
      border-radius: 999px;
      color: var(--ms-text);
      font-size: 0.85rem;

      &:hover {
        border-color: $primary;
        color: $primary;
      }
    }
  }

  &-group {
    & + & {
      margin-top: 0.5rem;
    }

    &-title {
      margin: 0.5rem 0.75rem 0.35rem;
      color: var(--ms-subtle);
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
    }
  }

  &-hit {
    display: flex;
    align-items: flex-start;
    gap: 0.75rem;
    padding: 0.65rem 0.75rem;
    border-radius: 10px;
    color: inherit;

    .hit-icon {
      display: grid;
      place-items: center;
      width: 28px;
      height: 28px;
      flex: none;
      border: 1px solid var(--ms-border);
      border-radius: 8px;
      background: #fff;
      color: var(--ms-subtle);
      font-weight: 700;
      font-size: 0.85rem;

      &:empty::before {
        content: '';
        width: 14px;
        height: 14px;
        background: currentColor;
        mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z'/%3E%3Cpath d='M14 3v5h5'/%3E%3C/svg%3E")
          no-repeat center / contain;
      }
    }

    .hit-body {
      display: flex;
      flex: 1;
      flex-direction: column;
      min-width: 0;
    }

    .hit-title {
      color: var(--ms-ink);
      font-weight: 600;
      font-size: 0.92rem;
    }

    .hit-path {
      color: var(--ms-subtle);
      font-size: 0.75rem;
    }

    .hit-excerpt {
      margin-top: 0.2rem;
      overflow: hidden;
      color: var(--ms-muted);
      font-size: 0.8rem;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    mark {
      padding: 0;
      background: rgba($primary, 0.14);
      color: inherit;
      border-radius: 2px;
    }

    .hit-enter {
      align-self: center;
      color: var(--ms-subtle);
      opacity: 0;
    }

    &.active {
      background: rgba($primary, 0.07);

      .hit-icon {
        border-color: rgba($primary, 0.35);
        color: $primary;
      }

      .hit-title {
        color: $primary;
      }

      .hit-enter {
        opacity: 1;
      }
    }
  }

  &-footer {
    display: flex;
    gap: 1.25rem;
    padding: 0.65rem 1.15rem;
    border-top: 1px solid var(--ms-border);
    background: var(--ms-surface);
    color: var(--ms-subtle);
    font-size: 0.75rem;

    kbd {
      margin-right: 0.2rem;
    }
  }
}

.search-enter-active,
.search-leave-active {
  transition: opacity 0.15s;

  .docs-search-panel {
    transition: transform 0.15s ease-out;
  }
}

.search-enter-from,
.search-leave-to {
  opacity: 0;

  .docs-search-panel {
    transform: translateY(-8px) scale(0.98);
  }
}
</style>
