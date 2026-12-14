<template>
  <div class="load-error" role="alert">
    <icon :icon="['fas', 'exclamation-circle']" class="load-error-icon" />
    <p class="load-error-text">{{ t('$phrases.loadError') }}</p>
    <button type="button" class="btn btn-light" @click="$emit('retry')">
      <icon :icon="['fas', 'redo']" class="me-2" />
      {{ t('$phrases.retry') }}
    </button>
  </div>
</template>

<script lang="ts">
import { defineComponent } from 'vue';
import { useI18n } from 'vue-i18n';

/** A request failed (offline, timeout, server error): explain and offer a retry */
export default defineComponent({
  name: 'LoadError',

  emits: ['retry'],

  setup() {
    const { t } = useI18n();
    return { t };
  }
});
</script>

<style lang="scss" scoped>
.load-error {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
  padding: 2rem 1.5rem;
  border: 1px dashed var(--ms-border-strong);
  border-radius: 12px;
  background: var(--ms-surface);
  text-align: center;
}

.load-error-icon {
  color: var(--ms-subtle);
  font-size: 1.5rem;
}

.load-error-text {
  max-width: 28rem;
  margin: 0;
  color: var(--ms-muted);
  font-size: 0.925rem;
}
</style>
