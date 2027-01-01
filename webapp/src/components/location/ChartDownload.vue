<template>
  <button
    type="button"
    class="chart-download"
    :aria-label="`${t('history.export.image')}: ${title}`"
    :title="t('history.export.image')"
    :disabled="busy"
    @click="save"
  >
    <icon :icon="['fas', 'download']" />
  </button>
</template>

<script setup lang="ts">
import { getCurrentInstance, ref } from 'vue';
import { useI18n } from 'vue-i18n';
import { drawImage, type ChartConfig } from '~/components/charts/image';
import type { Stripe } from '~/utils/climate';
import { downloadBlob } from '~/utils/download';
import type { Series } from '~/utils/meteostat';
import { useLocation } from './context';
import { MODEL_COLOR } from './chart';
import { slug } from './export';

/** Small button next to the title of a chart, saves it as an image */
const props = defineProps<{
  title: string;
  /** What the chart covers, e.g. its period */
  period?: string;
  /** Whose data is shown, if it isn't the location's own */
  name?: string;
  chart?: ChartConfig;
  stripes?: Stripe[];
  /** What a shaded background means */
  shaded?: string;
  /** For providers and licenses */
  series: Array<Series | null | undefined>;
}>();
const { t } = useI18n();
const { name: location } = useLocation();
const { $chart } = getCurrentInstance()!.appContext.config.globalProperties;

const busy = ref(false);
async function save() {
  busy.value = true;
  try {
    const name = props.name ?? location.value;
    const metas = props.series.flatMap((series) => (series ? [series.meta] : []));
    const unique = (list: string[]) => [...new Set(list.filter(Boolean))];
    const providers = unique(metas.flatMap((meta) => (meta.attribution ?? '').split(', ')));
    const licenses = unique(metas.flatMap((meta) => (meta.licenses ?? []).map((license) => license.name)));
    const blob = await drawImage($chart, {
      title: props.title,
      subtitle: [name, props.period].filter(Boolean).join(' · '),
      source: [`${t('data')}: ${providers.join(', ') || 'Meteostat'}`, ...licenses].join(' · '),
      chart: props.chart,
      stripes: props.stripes,
      shaded: props.shaded ? { text: props.shaded, color: MODEL_COLOR } : undefined
    });
    // Whole sentences would be too long for a file name
    const period = props.period && props.period.length < 40 ? props.period : '';
    downloadBlob(blob, `${slug(name, props.title, period)}.png`);
  } finally {
    busy.value = false;
  }
}
</script>

<style lang="scss" scoped>
@import '~/style/variables';

.chart-download {
  flex-shrink: 0;
  width: 30px;
  height: 30px;
  padding: 0;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--ms-subtle);
  font-size: 0.8rem;
  line-height: 1;
  transition:
    background 0.15s,
    color 0.15s;

  &:hover:not(:disabled) {
    background: var(--ms-surface-2);
    color: var(--ms-ink);
  }

  &:focus-visible {
    outline: 2px solid $primary;
  }
}
</style>

<i18n src="./location.i18n.json" />
