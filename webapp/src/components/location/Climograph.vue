<template>
  <!-- Two charts instead of two axes: side by side, or temperature above precipitation -->
  <div class="chart-pair">
    <div>
      <h3 class="chart-title">
        {{ t('$meteo.temp') }}
        <ChartDownload
          v-if="hasTemp"
          :title="t('$meteo.temp')"
          :period="period"
          :chart="{ type: 'bar', ...temperature }"
          :series="[normals]"
        />
      </h3>
      <Chart
        v-if="hasTemp"
        type="bar"
        :data="temperature.data"
        :options="temperature.options"
        :height="220"
        :label="t('$meteo.temp')"
      />
      <Placeholder v-else visuals="temperature" :text="t('missing.normals', { period })" />
    </div>
    <div>
      <h3 class="chart-title">
        {{ t('$meteo.prcp') }}
        <ChartDownload
          v-if="hasPrcp"
          :title="t('$meteo.prcp')"
          :period="period"
          :chart="{ type: 'bar', ...precipitation }"
          :series="[normals]"
        />
      </h3>
      <Chart
        v-if="hasPrcp"
        type="bar"
        :data="precipitation.data"
        :options="precipitation.options"
        :height="220"
        :label="t('$meteo.prcp')"
      />
      <Placeholder v-else visuals="precipitation" :text="t('missing.normals', { period })" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import Chart from '~/components/charts/Chart.vue';
import { normalValues } from '~/utils/climate';
import type { Series } from '~/utils/meteostat';
import ChartDownload from './ChartDownload.vue';
import { alignAxis, COLORS, INTERACTION, monthAxis, temperatureGradient, tooltip, valueAxis } from './chart';
import { useFormat } from './format';
import Placeholder from './Placeholder.vue';

/** Climate normals over the year: daily minimum to maximum with the mean, and precipitation */
const props = defineProps<{ normals: Series; period: string }>();
const { t } = useI18n();
const format = useFormat();

const values = computed(() => ({
  temp: normalValues(props.normals.data, 'temp'),
  tmin: normalValues(props.normals.data, 'tmin'),
  tmax: normalValues(props.normals.data, 'tmax'),
  prcp: normalValues(props.normals.data, 'prcp')
}));
const some = (list: Array<number | null>) => list.some((v) => v !== null);
const hasTemp = computed(() => some(values.value.temp) || some(values.value.tmax));
const hasPrcp = computed(() => some(values.value.prcp));

const labels = computed(() => format.monthNames('short'));
const title = (i: number) => format.monthNames('long')[i];
const temperature = computed(() => {
  const { temp, tmin, tmax } = values.value;
  return {
    data: {
      labels: labels.value,
      datasets: [
        {
          type: 'line',
          label: t('legend.mean'),
          data: temp,
          borderColor: '#fff',
          borderWidth: 0,
          pointRadius: 4,
          pointHoverRadius: 5,
          pointBorderWidth: 2,
          pointBorderColor: '#fff',
          pointBackgroundColor: 'rgb(43,52,66)'
        },
        {
          label: t('legend.range'),
          data: tmin.map((min, i) => (min !== null && tmax[i] !== null ? [min, tmax[i]] : null)),
          backgroundColor: (ctx: any) => temperatureGradient(ctx.chart, 0.85, format.settings.imperial),
          borderRadius: 6,
          borderSkipped: false,
          barPercentage: 0.62,
          maxBarThickness: 44,
          categoryPercentage: 1
        }
      ]
    },
    options: {
      layout: { autoPadding: false },
      interaction: INTERACTION,
      scales: {
        x: monthAxis(format.monthNames('narrow')),
        y: valueAxis(format.units.value.temp, { afterFit: alignAxis })
      },
      plugins: {
        legend: { display: false },
        tooltip: tooltip(title, (i) => [
          tmax[i] === null ? null : `${t('$params.tmax')}: ${format.temp(tmax[i]!)}`,
          temp[i] === null ? null : `${t('$params.tavg')}: ${format.temp(temp[i]!)}`,
          tmin[i] === null ? null : `${t('$params.tmin')}: ${format.temp(tmin[i]!)}`
        ])
      }
    }
  };
});

const precipitation = computed(() => {
  const { prcp } = values.value;
  return {
    data: {
      labels: labels.value,
      datasets: [
        {
          label: t('$params.prcp'),
          data: prcp,
          backgroundColor: COLORS.prcp,
          borderRadius: 4,
          barPercentage: 0.62,
          maxBarThickness: 44,
          categoryPercentage: 1
        }
      ]
    },
    options: {
      layout: { autoPadding: false },
      interaction: INTERACTION,
      scales: {
        x: monthAxis(format.monthNames('narrow')),
        y: valueAxis(format.units.value.prcp, { beginAtZero: true, afterFit: alignAxis, ticks: { maxTicksLimit: 4 } })
      },
      plugins: {
        legend: { display: false },
        tooltip: tooltip(title, (i) => [prcp[i] === null ? null : format.prcp(prcp[i]!)])
      }
    }
  };
});
</script>

<i18n src="./location.i18n.json" />
