<template>
  <p v-if="period && isOlderPeriod(period)" class="older-normals" role="note">
    <icon :icon="['fas', 'circle-info']" />
    <span>
      <strong>{{ t('olderNormals.title', { period: periodLabel([period.start, period.end]) }) }}</strong>
      {{ t(comparison ? 'olderNormals.comparison' : 'olderNormals.text', { latest: periodLabel(LATEST_PERIOD) }) }}
    </span>
  </p>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n';
import { isOlderPeriod, LATEST_PERIOD } from '~/utils/climate';
import { periodLabel } from './text';

/** Points out climate normals which aren't those of the latest reference period */
defineProps<{
  period?: { start: number; end: number } | null;
  /** The page shows measurements compared with the normals, not the normals themselves */
  comparison?: boolean;
}>();
const { t } = useI18n();
</script>

<style lang="scss" scoped>
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';

.older-normals {
  display: flex;
  gap: 0.6rem;
  align-items: baseline;
  margin: 1rem 0;
  padding: 0.65rem 0.9rem;
  border: 1px solid rgba($warning, 0.45);
  border-radius: var(--ms-radius);
  background: rgba($warning, 0.12);
  color: var(--ms-text);
  font-size: 0.875rem;
  line-height: 1.5;

  svg {
    flex-shrink: 0;
  }

  strong {
    color: var(--ms-ink);
  }
}
</style>

<i18n src="./location.i18n.json" />
