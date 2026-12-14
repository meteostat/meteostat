<template>
  <nav v-if="crumbs.length" class="doc-breadcrumbs" aria-label="Breadcrumb">
    <ol>
      <li>
        <router-link to="/docs" class="crumb-home" aria-label="Docs home">
          <svg
            viewBox="0 0 24 24"
            width="14"
            height="14"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z" />
          </svg>
        </router-link>
      </li>
      <li v-for="crumb in crumbs" :key="crumb.label">
        <router-link v-if="crumb.route" :to="crumb.route">{{ crumb.label }}</router-link>
        <span v-else>{{ crumb.label }}</span>
      </li>
      <li aria-current="page">
        {{ current }}
      </li>
    </ol>
  </nav>
</template>

<script setup lang="ts">
import type { Crumb } from '@content/types.ts';

defineProps<{ crumbs: Crumb[]; current: string }>();
</script>

<style lang="scss">
@import '~/style/variables';

.doc-breadcrumbs {
  margin-bottom: 1rem;

  ol {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.2rem;
    margin: 0;
    padding: 0;
    list-style: none;
    font-size: 0.8rem;
  }

  li {
    display: flex;
    align-items: center;
    gap: 0.2rem;
    color: var(--ms-subtle);

    + li::before {
      content: '';
      width: 14px;
      height: 14px;
      background-color: var(--ms-border-strong);
      mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m9 6 6 6-6 6'/%3E%3C/svg%3E")
        no-repeat center / contain;
    }

    &[aria-current] {
      color: var(--ms-muted);
      font-weight: 500;
    }
  }

  a {
    padding: 0.15rem 0.3rem;
    border-radius: 5px;
    color: var(--ms-muted);

    &:hover {
      background: var(--ms-surface-2);
      color: $primary;
    }
  }

  .crumb-home {
    display: grid;
    place-items: center;
    padding: 0.2rem 0.3rem;
  }
}
</style>
