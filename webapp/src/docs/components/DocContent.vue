<template>
  <div class="prose" @click="onClick">
    <ContentSegments :segments="segments" />
  </div>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router';
import type { Segment } from '@content/types.ts';
import ContentSegments from './ContentSegments.vue';

defineProps<{ segments: Segment[] }>();
const router = useRouter();

/**
 * One delegated handler for the static HTML:
 *  - internal links → client-side navigation
 *  - code block copy buttons
 */
async function onClick(event: MouseEvent) {
  const target = event.target as HTMLElement;

  const copy = target.closest<HTMLButtonElement>('.code-copy');
  if (copy) {
    const code = copy.closest('.code-block')?.querySelector('pre')?.innerText ?? '';
    try {
      await navigator.clipboard.writeText(code.replace(/\n$/, ''));
      copy.classList.add('copied');
      copy.querySelector('span')!.textContent = 'Copied';
      setTimeout(() => {
        copy.classList.remove('copied');
        copy.querySelector('span')!.textContent = 'Copy';
      }, 1600);
    } catch {
      // Clipboard unavailable (insecure context): leave the button as is
    }
    return;
  }

  const link = target.closest('a');
  if (
    !link ||
    event.defaultPrevented ||
    event.button !== 0 ||
    event.metaKey ||
    event.ctrlKey ||
    event.shiftKey ||
    event.altKey
  )
    return;
  const href = link.getAttribute('href') ?? link.getAttribute('xlink:href') ?? '';
  if (link.target === '_blank' || !href.startsWith('/') || href.startsWith('//')) {
    // In-page anchors: let the router scroll (keeps history + offset)
    if (href.startsWith('#')) {
      event.preventDefault();
      router.push({ hash: href });
    }
    return;
  }
  // Files (feeds, raw Markdown, JSON) are not routes
  if (/\.(xml|json|txt|csv|gz|parquet)$/.test(href.split(/[?#]/)[0])) return;
  event.preventDefault();
  router.push(href);
}
</script>
