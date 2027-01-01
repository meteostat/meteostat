<template>
  <div class="load-error" role="alert">
    <icon :icon="['fas', 'exclamation-circle']" class="load-error-icon" />
    <p class="load-error-text">{{ message }}</p>
    <button type="button" class="btn btn-light" @click="$emit('retry')">
      <icon :icon="['fas', 'redo']" class="me-2" />
      {{ t('$phrases.retry') }}
    </button>
  </div>
</template>

<script lang="ts">
import { computed, defineComponent, onBeforeUnmount, onMounted, ref } from 'vue';
import { useI18n } from 'vue-i18n';
import { ApiError } from '~/utils/api';

/**
 * A request failed (offline, timeout, server error, too many requests): explain, say when to try
 * again if that's known, and offer a retry
 */
export default defineComponent({
  name: 'LoadError',

  props: {
    /** What went wrong, for a more precise explanation */
    error: { type: null, default: null }
  },

  emits: ['retry'],

  setup(props) {
    const { t, locale } = useI18n();

    // The remaining time goes on while the message is shown
    const now = ref(Date.now());
    let timer: ReturnType<typeof setInterval> | undefined;
    onMounted(() => (timer = setInterval(() => (now.value = Date.now()), 15_000)));
    onBeforeUnmount(() => clearInterval(timer));

    const message = computed(() => {
      const error = props.error;
      if (!(error instanceof ApiError)) return t('$phrases.loadError');
      if (error.status === 503) return t('$phrases.busy');
      if (error.status !== 429) return t('$phrases.loadError');
      if (error.retryAt === undefined) return t('$phrases.limited');
      const minutes = Math.max(1, Math.ceil((error.retryAt - Math.max(now.value, Date.now())) / 60_000));
      const format = new Intl.RelativeTimeFormat(locale.value);
      const time = minutes <= 90 ? format.format(minutes, 'minute') : format.format(Math.ceil(minutes / 60), 'hour');
      return t('$phrases.limitedUntil', { time });
    });

    return { t, message };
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
