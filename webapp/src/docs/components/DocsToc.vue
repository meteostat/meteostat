<template>
  <!-- Desktop: sticky rail with scroll-spy -->
  <nav v-if="variant === 'rail'" class="toc-rail" aria-label="On this page">
    <p class="toc-title">On this page</p>
    <ul>
      <li v-for="item in items" :key="item.id" :class="[`level-${item.level}`, { active: item.id === activeId }]">
        <a :href="`#${item.id}`" @click.prevent="go(item.id)">{{ item.text }}</a>
      </li>
    </ul>
    <button type="button" class="toc-top" @click="toTop">
      <svg
        viewBox="0 0 24 24"
        width="13"
        height="13"
        fill="none"
        stroke="currentColor"
        stroke-width="2.25"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <path d="M12 19V5M5 12l7-7 7 7" />
      </svg>
      Back to top
    </button>
  </nav>

  <!-- Below xl: collapsible block above the content -->
  <details v-else class="toc-inline">
    <summary>
      On this page
      <svg
        viewBox="0 0 24 24"
        width="14"
        height="14"
        fill="none"
        stroke="currentColor"
        stroke-width="2.25"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <path d="m6 9 6 6 6-6" />
      </svg>
    </summary>
    <ul>
      <li v-for="item in items" :key="item.id" :class="`level-${item.level}`">
        <a :href="`#${item.id}`" @click.prevent="go(item.id)">{{ item.text }}</a>
      </li>
    </ul>
  </details>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { useRouter } from 'vue-router';
import type { TocItem } from '@content/types.ts';
import { SCROLL_OFFSET } from '~/utils/scroll';

const props = defineProps<{ items: TocItem[]; variant: 'rail' | 'inline' }>();
const router = useRouter();
const activeId = ref<string>();

const go = (id: string) => router.push({ hash: `#${id}` });
const toTop = () => window.scrollTo({ top: 0, behavior: 'smooth' });

/** The active heading is the last one that has scrolled past the sticky bar */
function update() {
  let current: string | undefined = props.items[0]?.id;
  for (const item of props.items) {
    const el = document.getElementById(item.id);
    if (el && el.getBoundingClientRect().top - SCROLL_OFFSET - 8 <= 0) current = item.id;
  }
  // At the very bottom, highlight the last heading
  if (window.innerHeight + window.scrollY >= document.body.scrollHeight - 4)
    current = props.items[props.items.length - 1]?.id;
  activeId.value = current;
}

let frame = 0;
const onScroll = () => {
  cancelAnimationFrame(frame);
  frame = requestAnimationFrame(update);
};

onMounted(() => {
  if (props.variant !== 'rail') return;
  window.addEventListener('scroll', onScroll, { passive: true });
  update();
});
onBeforeUnmount(() => window.removeEventListener('scroll', onScroll));
watch(
  () => props.items,
  () => requestAnimationFrame(update)
);
</script>

<style lang="scss">
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

.toc-rail,
.toc-inline {
  ul {
    margin: 0;
    padding: 0;
    list-style: none;
  }

  a {
    display: block;
    color: var(--ms-muted);
    font-size: 0.82rem;
    line-height: 1.45;
    transition: color 0.12s;

    &:hover {
      color: var(--ms-ink);
    }
  }
}

.toc-rail {
  .toc-title {
    margin: 0 0 0.75rem;
    color: var(--ms-ink);
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
  }

  ul {
    border-left: 1px solid var(--ms-border);
  }

  li {
    margin-left: -1px;
    border-left: 2px solid transparent;

    a {
      padding: 0.28rem 0 0.28rem 0.9rem;
    }

    &.level-3 a {
      padding-left: 1.7rem;
    }

    &.active {
      border-left-color: $primary;

      a {
        color: $primary;
        font-weight: 550;
      }
    }
  }

  .toc-top {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    margin-top: 1rem;
    padding: 0;
    border: 0;
    background: none;
    color: var(--ms-subtle);
    font-size: 0.78rem;

    &:hover {
      color: $primary;
    }
  }
}

.toc-inline {
  margin: 0 0 1.75rem;
  border: 1px solid var(--ms-border);
  border-radius: var(--ms-radius);
  background: var(--ms-surface);

  @include media-breakpoint-up(xl) {
    display: none;
  }

  summary {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.65rem 1rem;
    color: var(--ms-ink);
    font-size: 0.85rem;
    font-weight: 600;
    cursor: pointer;
    list-style: none;

    &::-webkit-details-marker {
      display: none;
    }

    svg {
      transition: transform 0.15s;
    }
  }

  &[open] summary {
    border-bottom: 1px solid var(--ms-border);

    svg {
      transform: rotate(180deg);
    }
  }

  ul {
    padding: 0.6rem 1rem 0.8rem;
  }

  li {
    padding: 0.2rem 0;

    &.level-3 {
      padding-left: 0.9rem;
    }
  }
}
</style>
