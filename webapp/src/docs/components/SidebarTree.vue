<template>
  <ul>
    <li v-for="item in items" :key="key(item)">
      <!-- Page -->
      <div v-if="item.type === 'doc'" class="nav-row" :class="{ active: item.route === active }">
        <router-link :to="item.route" class="nav-link-label" :aria-current="item.route === active ? 'page' : undefined">
          {{ item.label }}
        </router-link>
      </div>

      <!-- External link -->
      <div v-else-if="item.type === 'link'" class="nav-row">
        <a :href="item.href" class="nav-link-label" target="_blank" rel="noopener noreferrer">
          {{ item.label }}
          <svg
            class="nav-external"
            viewBox="0 0 24 24"
            width="12"
            height="12"
            fill="none"
            stroke="currentColor"
            stroke-width="2.25"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="M7 17 17 7M8 7h9v9" />
          </svg>
        </a>
      </div>

      <!-- Category -->
      <template v-else>
        <div class="nav-row" :class="{ active: item.route === active }">
          <router-link
            v-if="item.route"
            :to="item.route"
            class="nav-link-label is-category"
            :aria-current="item.route === active ? 'page' : undefined"
            @click="opened.add(key(item))"
          >
            {{ item.label }}
          </router-link>
          <button v-else type="button" class="nav-link-label is-category" @click="toggle(item)">
            {{ item.label }}
          </button>
          <button
            type="button"
            class="nav-toggle"
            :class="{ open: isOpen(item) }"
            :aria-expanded="isOpen(item)"
            :aria-label="`${isOpen(item) ? 'Collapse' : 'Expand'} ${item.label}`"
            @click="toggle(item)"
          >
            <svg
              viewBox="0 0 24 24"
              width="14"
              height="14"
              fill="none"
              stroke="currentColor"
              stroke-width="2.25"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="m9 6 6 6-6 6" />
            </svg>
          </button>
        </div>
        <SidebarTree v-if="isOpen(item)" :items="item.items" :active="active" :depth="depth + 1" />
      </template>
    </li>
  </ul>
</template>

<script setup lang="ts">
import { reactive, watch } from 'vue';
import type { SidebarItem } from '@content/types.ts';

const props = defineProps<{ items: SidebarItem[]; active: string; depth: number }>();

type Category = Extract<SidebarItem, { type: 'category' }>;

const key = (item: SidebarItem) =>
  item.type === 'link' ? item.href : item.type === 'doc' ? item.route : `cat:${item.label}:${item.route ?? ''}`;

const contains = (item: Category, route: string): boolean =>
  item.route === route ||
  item.items.some((i) => (i.type === 'doc' ? i.route === route : i.type === 'category' && contains(i, route)));

// Categories along the active path open automatically; the visitor can toggle any category
const opened = reactive(new Set<string>());
const closed = reactive(new Set<string>());

watch(
  () => props.active,
  (route) => {
    for (const item of props.items) {
      if (item.type === 'category' && contains(item, route)) {
        opened.add(key(item));
        closed.delete(key(item));
      }
    }
  },
  { immediate: true }
);

const isOpen = (item: Category) => !closed.has(key(item)) && (opened.has(key(item)) || !item.collapsed);

function toggle(item: Category) {
  const k = key(item);
  if (isOpen(item)) {
    closed.add(k);
    opened.delete(k);
  } else {
    opened.add(k);
    closed.delete(k);
  }
}
</script>
