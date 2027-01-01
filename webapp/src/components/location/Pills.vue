<template>
  <div class="pills" role="group" :aria-label="label">
    <button
      v-for="option in options"
      :key="option.value"
      type="button"
      :class="{ active: option.value === modelValue }"
      :aria-pressed="option.value === modelValue"
      :disabled="option.disabled"
      :title="option.title"
      @click="$emit('update:modelValue', option.value)"
    >
      <icon v-if="option.icon" :icon="['fas', option.icon]" class="pill-icon" />{{ option.label }}
    </button>
  </div>
</template>

<script setup lang="ts" generic="T extends string">
/** Switch between a few options, e.g. the parameter of a chart */
defineProps<{
  modelValue: T;
  options: Array<{ value: string; label: string; icon?: string; disabled?: boolean; title?: string }>;
  label: string;
}>();
defineEmits<{ 'update:modelValue': [value: any] }>();
</script>

<style lang="scss" scoped>
@import '~/style/variables';

.pills {
  display: inline-flex;
  max-width: 100%;
  overflow-x: auto;
  padding: 3px;
  border-radius: 9px;
  background: var(--ms-surface-2);
  scrollbar-width: none;

  &::-webkit-scrollbar {
    display: none;
  }

  button {
    flex-shrink: 0;
    padding: 0.28rem 0.7rem;
    border: 0;
    border-radius: 7px;
    background: transparent;
    color: var(--ms-muted);
    font-size: 0.8rem;
    font-weight: 500;
    white-space: nowrap;
    transition:
      background 0.15s,
      color 0.15s;

    &:hover:not(:disabled) {
      color: var(--ms-ink);
    }

    &:disabled {
      opacity: 0.45;
    }

    .pill-icon {
      margin-right: 0.4rem;
      color: var(--ms-subtle);
      font-size: 0.75rem;
    }

    &.active .pill-icon {
      color: $primary;
    }

    &.active {
      background: #fff;
      box-shadow: var(--ms-shadow-sm);
      color: var(--ms-ink);
    }
  }
}
</style>
