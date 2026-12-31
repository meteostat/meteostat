<template>
  <aside v-if="visible" class="docs-ad" :class="`docs-ad-${placement}`" aria-label="Advertisement">
    <span v-if="placement === 'article'" class="docs-ad-label">Advertisement</span>
    <!-- A fresh ad per page view, like the app pages (which remount per route) -->
    <Ad :key="route.path" :slot-id="SLOT_ID" />
  </aside>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue';
import { useRoute } from 'vue-router';
import Ad from '~/components/Ad.vue';

/**
 * AdSense units on docs pages:
 *
 *  - rail:    below the "On this page" rail (xl and up, where the rail is shown)
 *  - article: after the article content (all screen sizes)
 *
 * An ad in a hidden container has no width, which AdSense rejects, so the rail placement is only
 * rendered where the rail is shown. Client-only, so pre-rendered pages and hydration agree.
 */
const props = defineProps<{ placement: 'rail' | 'article' }>();

/** Same unit as the station/place sidebar; give the article placement its own unit for separate reporting */
const SLOT_ID = '3216865845';

/** Screens a placement is rendered on (all: the article always has a width) */
const MEDIA = {
  rail: '(min-width: 1200px)',
  article: 'all'
};

const route = useRoute();
const visible = ref(false);
let query: MediaQueryList | undefined;
const update = () => (visible.value = !!query?.matches);

onMounted(() => {
  query = window.matchMedia(MEDIA[props.placement]);
  update();
  query.addEventListener('change', update);
});
onBeforeUnmount(() => query?.removeEventListener('change', update));
</script>

<style lang="scss">
.docs-ad-rail {
  margin-top: 2rem;
}

.docs-ad-article {
  /* The footer's top border separates it from the links below */
  margin-top: 3rem;

  /* Reserve space, so the footer links don't jump when the ad loads */
  ins.adsbygoogle {
    min-height: 100px;
  }
}

/* Replaced by the note for visitors with an ad blocker (Ad.vue) */
.docs-ad:has(.support-note) .docs-ad-label {
  display: none;
}

/* No ad delivered: hide the label and the reserved space too */
.docs-ad:has(ins[data-ad-status='unfilled']) {
  display: none;
}

.docs-ad-label {
  display: block;
  margin-bottom: 0.5rem;
  font-size: 0.6875rem;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--ms-muted);
}
</style>
