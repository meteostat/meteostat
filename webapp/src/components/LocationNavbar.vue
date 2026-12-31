<template>
  <nav class="subbar location-bar" :aria-label="name">
    <div class="subbar-inner">
      <!-- Name of the location, once the page header has scrolled away: back to top -->
      <button
        type="button"
        class="location-bar-name"
        :class="{ visible: scrolled }"
        :title="name"
        :tabindex="scrolled ? 0 : -1"
        :aria-hidden="!scrolled"
        @click="scrollTop"
      >
        <img :src="flagUrl(country)" class="location-bar-flag" alt="" width="20" height="15">
        <span>{{ name }}</span>
      </button>
      <div ref="tabList" class="subbar-tabs location-bar-tabs">
        <router-link
          v-for="tab in tabs"
          :key="tab.key"
          :to="tab.to"
          class="subbar-tab"
          active-class=""
          exact-active-class=""
          :class="{ active: tab.active, aside: tab.aside }"
          :aria-current="tab.active ? 'page' : undefined"
        >
          {{ tab.title }}
          <icon v-if="tab.aside" :icon="['fas', 'arrow-right']" class="location-bar-leave" />
        </router-link>
      </div>
      <!-- Actions of the page (data source, date range), rendered here by the page and its tabs -->
      <div id="location-bar-actions" class="location-bar-actions" />
    </div>
  </nav>
</template>

<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import type { RouteLocationRaw } from 'vue-router';
import { flagUrl } from '~/utils/flags';

/** Sticky bar of station and place pages with their tabs */
const props = defineProps<{
  name: string;
  country: string;
  /** `aside`: leads to another page, apart from the tabs */
  tabs: Array<{ key: string; title: string; to: RouteLocationRaw; active: boolean; aside?: boolean }>;
}>();

const tabList = ref<HTMLElement>();
/** The page header has scrolled away: main navbar, sub bar and header above the content */
const HEADER_BOTTOM = 160;
const scrolled = ref(false);
const onScroll = () => {
  scrolled.value = window.scrollY > HEADER_BOTTOM;
};

/** Small screens: keep the active tab visible when the tabs scroll horizontally */
function revealActiveTab(behavior: ScrollBehavior) {
  const list = tabList.value;
  const active = list?.querySelector<HTMLElement>('.active');
  if (!list || !active || list.scrollWidth <= list.clientWidth) return;
  const offset = active.getBoundingClientRect().left - list.getBoundingClientRect().left;
  list.scrollTo({ left: list.scrollLeft + offset - (list.clientWidth - active.offsetWidth) / 2, behavior });
}
watch(
  () => props.tabs.findIndex((tab) => tab.active),
  () => nextTick(() => revealActiveTab('smooth'))
);

const scrollTop = () => window.scrollTo({ top: 0, behavior: 'smooth' });

onMounted(() => {
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
  revealActiveTab('auto');
});
onBeforeUnmount(() => window.removeEventListener('scroll', onScroll));
</script>

<style lang="scss" scoped>
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

// Shared bar styles: src/style/subbar.scss
.location-bar {
  z-index: 1021;

  .subbar-inner {
    gap: 0.75rem;
  }

  &-name {
    display: flex;
    flex-shrink: 1;
    align-items: center;
    gap: 0.6rem;
    min-width: 0;
    max-width: 0;
    padding: 0;
    border: 0;
    background: none;
    color: var(--ms-ink);

    // Phones: the space is needed for the tabs
    overflow: hidden;
    margin-right: -0.75rem;
    opacity: 0;
    transition:
      max-width 0.2s,
      margin 0.2s,
      opacity 0.2s;

    @include media-breakpoint-up(md) {
      &.visible {
        max-width: 260px;
        margin-right: 0;
        opacity: 1;
      }
    }

    span {
      overflow: hidden;
      font-size: 1rem;
      font-weight: 600;
      letter-spacing: -0.01em;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  &-flag {
    flex-shrink: 0;
    width: 20px;
    height: 15px;
    border-radius: 2px;
    box-shadow: 0 0 0 1px rgb(0 0 0 / 8%);
    object-fit: cover;
  }

  // Short divider between name and sections
  &-name::after {
    content: '';
    flex-shrink: 0;
    width: 1px;
    height: 20px;
    margin-left: 0.3rem;
    background: var(--ms-border-strong);
  }

  &-tabs {
    flex: 1;
    overflow-x: auto;
    scrollbar-width: none;
    // Fade out the tabs at the right edge when they overflow
    mask-image: linear-gradient(to right, #000 calc(100% - 1.5rem), transparent);

    &::-webkit-scrollbar {
      display: none;
    }

    @include media-breakpoint-up(lg) {
      mask-image: none;
    }

    // Overlap the bar's bottom border: the scroll container would clip an underline below it
    height: calc(100% + 1px);
    margin-bottom: -1px;

    .subbar-tab.active::after {
      bottom: 0;
    }

    // Points out of the page (↗)
    .location-bar-leave {
      margin-left: 0.1rem;
      font-size: 0.7rem;
      transform: rotate(-45deg);
    }

    .aside {
      // The last one can be scrolled out of the fade
      @include media-breakpoint-down(lg) {
        margin-right: 1.25rem;
      }

      @include media-breakpoint-up(lg) {
        margin-left: auto;
      }
    }
  }

  &-actions {
    display: flex;
    flex-shrink: 0;
    gap: 0.5rem;
    align-items: center;

    &:empty {
      display: none;
    }

    // Compact to fit the bar (same height as the docs search)
    :deep(.btn),
    :deep(.station-selector-btn) {
      display: inline-flex;
      align-items: center;
      height: 36px;
      padding: 0 0.75rem;
      font-size: 0.85rem;
    }

    // Place pages: the station picker comes first, whatever order the parts are rendered in
    :deep(.location-bar-station) {
      order: -1;
    }
  }
}
</style>
