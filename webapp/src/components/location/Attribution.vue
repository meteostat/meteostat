<template>
  <p v-if="attribution.length" class="attribution">
    {{ t('data') }}: {{ attribution.join(', ') }}
    <template v-for="license in licenses" :key="license.name">
      · <a v-if="license.url" :href="license.url" target="_blank" rel="noopener license">{{ license.name }}</a>
      <template v-else>{{ license.name }}</template>
    </template>
  </p>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import type { License, Series } from '~/utils/meteostat';

/** Providers and licenses of the data shown, as given by the API */
const props = defineProps<{ series: Array<Series | null | undefined> }>();
const { t } = useI18n();
const metas = computed(() => props.series.flatMap((series) => (series ? [series.meta] : [])));
const attribution = computed(() => [
  ...new Set(metas.value.flatMap((meta) => (meta.attribution ? meta.attribution.split(', ') : [])))
]);
const licenses = computed(() => [
  ...new Map(metas.value.flatMap((meta) => meta.licenses ?? []).map((l): [string, License] => [l.name, l])).values()
]);
</script>

<style lang="scss" scoped>
.attribution {
  margin: 1.75rem 0 0;
  color: var(--ms-subtle);
  font-size: 0.8rem;

  a {
    color: inherit;
    text-decoration: underline;
  }
}
</style>

<i18n src="./location.i18n.json" />
