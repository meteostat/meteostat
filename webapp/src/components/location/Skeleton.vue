<template>
  <div class="skeleton" :style="{ height: `${height}px` }" aria-hidden="true" />
</template>

<script setup lang="ts">
/** Placeholder with the height of the content that is loading */
defineProps<{ height: number }>();
</script>

<style lang="scss" scoped>
.skeleton {
  border-radius: var(--ms-radius);
  background: linear-gradient(100deg, var(--ms-surface-2) 40%, var(--ms-surface) 50%, var(--ms-surface-2) 60%);
  background-size: 200% 100%;
  animation: skeleton 1.4s linear infinite;

  @media (prefers-reduced-motion: reduce) {
    animation: none;
  }
}

@keyframes skeleton {
  from {
    background-position: 150% 0;
  }
  to {
    background-position: -50% 0;
  }
}
</style>
