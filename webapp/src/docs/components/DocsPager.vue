<template>
  <nav v-if="prev || next" class="doc-pager" aria-label="Pagination">
    <router-link v-if="prev" :to="prev.route" class="doc-pager-link prev">
      <span class="doc-pager-hint">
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
          <path d="M19 12H5M11 18l-6-6 6-6" />
        </svg>
        Previous
      </span>
      <span class="doc-pager-label">{{ prev.label }}</span>
    </router-link>
    <span v-else />
    <router-link v-if="next" :to="next.route" class="doc-pager-link next">
      <span class="doc-pager-hint">
        Next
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
          <path d="M5 12h14M13 6l6 6-6 6" />
        </svg>
      </span>
      <span class="doc-pager-label">{{ next.label }}</span>
    </router-link>
  </nav>
</template>

<script setup lang="ts">
defineProps<{ prev?: { label: string; route: string }; next?: { label: string; route: string } }>();
</script>

<style lang="scss">
@import '~/style/variables';

.doc-pager {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
  margin-top: 2rem;

  &-link {
    display: flex;
    flex-direction: column;
    gap: 0.2rem;
    padding: 0.9rem 1.1rem;
    border: 1px solid var(--ms-border);
    border-radius: var(--ms-radius-lg);
    transition:
      border-color 0.15s,
      box-shadow 0.15s;

    &:hover {
      border-color: rgba($primary, 0.45);
      box-shadow: var(--ms-shadow);

      .doc-pager-label {
        color: $primary;
      }
    }

    &.next {
      align-items: flex-end;
      text-align: right;
    }
  }

  &-hint {
    display: inline-flex;
    align-items: center;
    gap: 0.3rem;
    color: var(--ms-subtle);
    font-size: 0.75rem;
    font-weight: 500;
  }

  &-label {
    color: var(--ms-ink);
    font-weight: 600;
    transition: color 0.15s;
  }
}
</style>
