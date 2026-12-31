<template>
  <p v-if="reference" class="reference-note">
    <icon :icon="['fas', 'tower-broadcast']" />
    <i18n-t keypath="reference.text" tag="span" scope="parent">
      <template #station>
        <router-link :to="$lp(`/station/${reference.id}`)">{{ reference.name }}</router-link>
      </template>
      <template #distance>{{ format.distance(reference.distance / 1000) }}</template>
    </i18n-t>
  </p>
  <p v-else-if="interpolated" class="reference-note">
    <icon :icon="['fas', 'circle-info']" />
    <span>{{ t('reference.none') }}</span>
  </p>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import { useLocation } from './context';
import { useFormat } from './format';

/** Places: which station the comparisons over time are based on (src/utils/reference.ts) */
const { t } = useI18n();
const format = useFormat();
const { reference, comparison } = useLocation();
const interpolated = computed(() => comparison.value !== null && !comparison.value.station);
</script>

<style lang="scss" scoped>
.reference-note {
  display: flex;
  gap: 0.6rem;
  align-items: baseline;
  margin: 0 0 1rem;
  padding: 0.65rem 0.9rem;
  border-radius: var(--ms-radius);
  background: var(--ms-surface-2);
  color: var(--ms-muted);
  font-size: 0.85rem;
  line-height: 1.5;

  svg {
    flex-shrink: 0;
    color: var(--ms-subtle);
  }

  a {
    font-weight: 600;
  }
}
</style>

<i18n src="./location.i18n.json" />
