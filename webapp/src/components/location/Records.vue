<template>
  <Section id="records" :title="t('overview.records')">
    <Placeholder v-if="!records.length" visuals="figures" :text="t('missing.records')" :height="170" />
    <template v-else>
      <KpiRow :items="records" class="mt-1 mb-3" />
      <p class="chart-note">
        {{ t('overview.recordsNote', { since: monthly[0].time.slice(0, 4) }) }}
        <ReferenceSource tab="overview" />
      </p>
    </template>
  </Section>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import Section from '~/components/dashboard/Section.vue';
import type { Row } from '~/utils/meteostat';
import { useFormat } from './format';
import KpiRow from './KpiRow.vue';
import Placeholder from './Placeholder.vue';
import { recordKpis } from './records';
import ReferenceSource from './ReferenceSource.vue';

/** Highest and lowest values since the measurements began */
const props = defineProps<{ monthly: Row[]; annual: Row[] }>();
const { t } = useI18n();
const format = useFormat();
const records = computed(() => recordKpis(t, format, props.monthly, props.annual));
</script>

<i18n src="./location.i18n.json" />
