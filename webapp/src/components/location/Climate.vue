<template>
  <LoadError v-if="error" :error="error" @retry="retry" />
  <template v-else>
    <template v-if="!current">
      <Skeleton :height="110" class="mt-3" />
      <Skeleton :height="380" class="mt-3" />
      <Skeleton :height="260" class="mt-3" />
    </template>

    <template v-else>
      <OlderNormals v-if="hasData" :period="current.meta.period" />
      <Section
        v-if="kpis.length"
        id="normals"
        first
        :title="t('climate.normals')"
        :subtitle="t('averages', { period: period }).replace(/\.$/, '')"
      >
        <KpiRow :items="kpis" class="mt-4" />
      </Section>

      <Section id="temp" :first="!kpis.length" :title="t('$meteo.temp')">
        <template v-if="hasTemp" #tools>
          <ChartDownload
            :title="t('$meteo.temp')"
            :period="period"
            :chart="{ type: 'line', ...temperature }"
            :series="[current]"
          />
        </template>
        <Placeholder
          v-if="!hasTemp"
          visuals="lines"
          :text="t('missing.normals', { period: period })"
          :height="260"
          :alternative="alternative"
          tab="climate"
        />
        <template v-else>
          <Chart
            type="line"
            :data="temperature.data"
            :options="temperature.options"
            :height="320"
            :label="t('$meteo.temp')"
          />
          <p v-if="has('txmx')" class="chart-note">{{ t('climate.extremesNote') }}</p>
        </template>
      </Section>

      <div class="dash-pair">
        <Section id="prcp" :title="t('$meteo.prcp')">
          <template v-if="has('prcp')" #tools>
            <ChartDownload
              :title="t('$meteo.prcp')"
              :period="period"
              :chart="{ type: 'bar', ...bars('prcp') }"
              :series="[current]"
            />
          </template>
          <Placeholder v-if="!has('prcp')" visuals="precipitation" :text="t('missing.normals', { period: period })" />
          <Chart
            v-else
            type="bar"
            :data="bars('prcp').data"
            :options="bars('prcp').options"
            :height="230"
            :label="t('$meteo.prcp')"
          />
        </Section>
        <Section v-if="has('tsun')" id="tsun" :title="t('$meteo.sunshine')">
          <template #tools>
            <ChartDownload
              :title="t('$meteo.sunshine')"
              :period="period"
              :chart="{ type: 'bar', ...bars('tsun') }"
              :series="[current]"
            />
          </template>
          <Chart
            type="bar"
            :data="bars('tsun').data"
            :options="bars('tsun').options"
            :height="230"
            :label="t('$meteo.sunshine')"
          />
        </Section>
      </div>

      <div class="dash-slot">
        <Ad slot-id="3216865845" />
      </div>

      <!-- All values -->
      <Section id="table" :title="t('climate.table')">
        <template v-if="hasData" #actions>
          <ExportMenu :rows="current.data" :parameters="ROWS.filter(has)" :meta="current.meta" resolution="normals" />
        </template>
        <Placeholder v-if="!hasData" visuals="table" :text="t('missing.normals', { period: period })" />
        <template v-else>
          <div class="table-responsive climate-table">
            <table>
              <thead>
                <tr>
                  <th scope="col">
                    <span class="visually-hidden">{{ t('parameter') }}</span>
                  </th>
                  <th v-for="(name, i) in shortMonths" :key="i" scope="col">{{ name }}</th>
                  <th scope="col">{{ t('climate.year') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="row in table" :key="row.key">
                  <th scope="row">
                    {{ row.label }} <small>{{ row.unit }}</small>
                  </th>
                  <td v-for="(cell, i) in row.cells" :key="i" :style="cell.style">{{ cell.text }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <p class="chart-note">{{ tableNote }}</p>
        </template>
      </Section>

      <!-- Records of all years, whatever the reference period -->
      <LoadError v-if="historyError" :error="historyError" class="mt-4" @retry="retryHistory" />
      <Skeleton v-else-if="!history" :height="260" class="mt-4" />
      <template v-else>
        <Records :monthly="history.monthly.data" :annual="history.annual.data" />
        <ReferenceNote v-if="!reference" class="mt-3" />
      </template>

      <div v-if="hasData" class="dash-slot">
        <Ad slot-id="3216865845" />
      </div>

      <Attribution :series="[current, history?.monthly]" />
    </template>
  </template>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import Ad from '~/components/Ad.vue';
import Chart from '~/components/charts/Chart.vue';
import LoadError from '~/components/alerts/LoadError.vue';
import Section from '~/components/dashboard/Section.vue';
import { annualValue, isTotal, normalValues, yearsPerMonth } from '~/utils/climate';
import { fetchSeries, type Parameter } from '~/utils/meteostat';
import Attribution from './Attribution.vue';
import ChartDownload from './ChartDownload.vue';
import {
  COLORS,
  INTERACTION,
  KPI_ICONS,
  monthAxis,
  temperatureColor,
  temperatureIcon,
  tooltip,
  valueAxis,
  withAlpha
} from './chart';
import { climateOptions, useAlternative, useAsync, useComparison, useLocation } from './context';
import ExportMenu from './ExportMenu.vue';
import { useFormat } from './format';
import KpiRow, { type Kpi } from './KpiRow.vue';
import OlderNormals from './OlderNormals.vue';
import Placeholder from './Placeholder.vue';
import Records from './Records.vue';
import ReferenceNote from './ReferenceNote.vue';
import Skeleton from './Skeleton.vue';
import { climateText, periodLabel } from './text';

const { t } = useI18n();
const format = useFormat();
const { settings } = format;
const { source, reference } = useLocation();
const options = computed(() => climateOptions(source.value, settings));

/* Normals -------------------------------------------------------------------- */

const { data: current, error, retry } = useAsync(() => fetchSeries('normals', source.value, options.value));
const period = computed(() => {
  const given = current.value?.meta.period;
  return given ? periodLabel([given.start, given.end]) : '';
});

/* Records -------------------------------------------------------------------- */

/** All years; for places those of the station which is also used on the other tabs */
const {
  data: history,
  error: historyError,
  retry: retryHistory
} = useComparison((from) => {
  const all = climateOptions(from, settings);
  return Promise.all([fetchSeries('monthly', from, all), fetchSeries('annual', from, all)]).then(
    ([monthly, annual]) => ({ monthly, annual })
  );
});

/* Values --------------------------------------------------------------------- */

/**
 * The API's extremes of a period may be those of a single year, unlike its averages. Months with too
 * few years are left out; only possible for stations, places' normals are those of many stations.
 */
const enoughYears = computed(() => {
  const given = current.value?.meta.period;
  if (!given || !history.value || !source.value.station) return null;
  const rows = history.value.monthly.data;
  const of = (parameter: Parameter) =>
    yearsPerMonth(rows, parameter, [given.start, given.end]).map(
      (years) => years >= 0.9 * (given.end - given.start + 1)
    );
  return { txmx: of('txmx'), txmn: of('txmn') };
});
const values = (parameter: Parameter) => {
  const all = normalValues(current.value?.data ?? [], parameter);
  if (parameter !== 'txmx' && parameter !== 'txmn') return all;
  return all.map((value, i) => (enoughYears.value?.[parameter][i] === false ? null : value));
};
const has = (parameter: Parameter) => values(parameter).some((v) => v !== null);
const hasTemp = computed(() => (['temp', 'tmax', 'tmin'] as const).some(has));
const hasData = computed(() => (['temp', 'tmin', 'tmax', 'prcp', 'tsun', 'pres'] as const).some(has));
const alternative = useAlternative(() => current.value !== null && !has('temp'), format.locale.value);

const kpis = computed<Kpi[]>(() => {
  const tile = (label: string, parameter: 'temp' | 'prcp' | 'tsun', text: (v: number) => string) => {
    const value = annualValue(parameter, values(parameter));
    if (value === null) return [];
    return [
      {
        label,
        value: text(value),
        icon: parameter === 'temp' ? temperatureIcon('half', value, settings.imperial) : KPI_ICONS[parameter],
        note: t(parameter === 'temp' ? 'climate.perYearMean' : 'climate.perYear'),
        minor: parameter === 'tsun'
      }
    ];
  };
  const climate = current.value?.meta.climate;
  return [
    ...tile(t('climate.annualTemp'), 'temp', format.temp),
    ...tile(t('climate.annualPrcp'), 'prcp', format.prcp),
    ...tile(t('climate.annualTsun'), 'tsun', format.hours),
    ...(climate
      ? [
          {
            label: t('climate.type'),
            value: climate,
            note: climateText(t, climate),
            icon: KPI_ICONS.climate,
            minor: true
          }
        ]
      : [])
  ];
});

/* Charts --------------------------------------------------------------------- */

const shortMonths = computed(() => format.monthNames('short'));
const longMonths = computed(() => format.monthNames('long'));

const temperature = computed(() => {
  const line = (parameter: 'tmax' | 'temp' | 'tmin') => ({
    label: t(`$params.${parameter === 'temp' ? 'tavg' : parameter}`),
    data: values(parameter),
    borderColor: COLORS[parameter],
    backgroundColor: COLORS[parameter],
    borderWidth: 2,
    pointRadius: 3,
    pointHoverRadius: 5,
    pointBorderColor: '#fff',
    cubicInterpolationMode: 'monotone'
  });
  const parameters = (['tmax', 'temp', 'tmin'] as const).filter(has);
  const [low, high] = [values('txmn'), values('txmx')];
  const datasets: any[] = parameters.map(line);
  if (high.some((v) => v !== null)) {
    datasets.push({
      type: 'bar',
      label: t('climate.extremes'),
      data: low.map((min, i) => (min !== null && high[i] !== null ? [min, high[i]] : null)),
      backgroundColor: '#e9edf3',
      borderRadius: 5,
      borderSkipped: false,
      barPercentage: 0.45,
      maxBarThickness: 44
    });
  }
  return {
    data: { labels: shortMonths.value, datasets },
    options: {
      interaction: INTERACTION,
      scales: {
        x: monthAxis(format.monthNames('narrow'), { offset: true }),
        y: valueAxis(format.units.value.temp, { ticks: { maxTicksLimit: 9 } })
      },
      plugins: {
        tooltip: tooltip(
          (i) => longMonths.value[i],
          (i) => [
            ...parameters.map((parameter) => {
              const value = values(parameter)[i];
              if (value === null) return null;
              return `${t(`$params.${parameter === 'temp' ? 'tavg' : parameter}`)}: ${format.temp(value)}`;
            }),
            low[i] === null || high[i] === null
              ? null
              : `${t('climate.extremes')}: ${format.number(low[i]!)} … ${format.temp(high[i]!)}`
          ]
        )
      }
    }
  };
});

function bars(parameter: 'prcp' | 'tsun') {
  const data = values(parameter).map((v) => (v === null || parameter === 'prcp' ? v : v / 60));
  const text = (value: number) =>
    parameter === 'prcp' ? format.prcp(value) : `${format.number(value, 0)} ${format.units.value.tsun}`;
  return {
    data: {
      labels: shortMonths.value,
      datasets: [
        {
          data,
          backgroundColor: COLORS[parameter],
          borderRadius: 4,
          barPercentage: 0.62,
          categoryPercentage: 1,
          maxBarThickness: 44
        }
      ]
    },
    options: {
      interaction: INTERACTION,
      scales: {
        x: monthAxis(format.monthNames('narrow')),
        y: valueAxis(format.units.value[parameter], { beginAtZero: true, ticks: { maxTicksLimit: 5 } })
      },
      plugins: {
        legend: { display: false },
        tooltip: tooltip(
          (i) => longMonths.value[i],
          (i) => [
            data[i] === null ? null : `${t(`$meteo.${parameter === 'prcp' ? 'prcp' : 'sunshine'}`)}: ${text(data[i]!)}`
          ]
        )
      }
    }
  };
}

/* Table ---------------------------------------------------------------------- */

const ROWS = ['txmx', 'tmax', 'temp', 'tmin', 'txmn', 'prcp', 'tsun', 'pres'] as const;
type TableParameter = (typeof ROWS)[number];

/** Black or white, whichever is readable on the colour */
const textColor = (hex: string) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  return (r * 299 + g * 587 + b * 114) / 1000 > 145 ? '#0f1b2d' : '#fff';
};

const rowLabel = (parameter: TableParameter) =>
  ['txmx', 'txmn'].includes(parameter)
    ? t(`record.${parameter === 'txmx' ? 'hottest' : 'coldest'}`)
    : t(
        parameter === 'temp'
          ? '$params.tavg'
          : parameter === 'prcp'
            ? '$meteo.prcp'
            : parameter === 'tsun'
              ? '$meteo.sunshine'
              : `$params.${parameter}`
      );
const isTemperature = (parameter: TableParameter) => !['prcp', 'tsun', 'pres'].includes(parameter);
const unitOf = (parameter: TableParameter) =>
  isTemperature(parameter) ? format.units.value.temp : format.units.value[parameter as 'prcp' | 'tsun' | 'pres'];

/** Twelve months and the year */
function withYear(parameter: TableParameter): Array<number | null> {
  const months = values(parameter).map((v) => (v !== null && parameter === 'tsun' ? v / 60 : v));
  const known = months.filter((v): v is number => v !== null);
  let year: number | null;
  if (parameter === 'txmx') year = known.length === 12 ? Math.max(...known) : null;
  else if (parameter === 'txmn') year = known.length === 12 ? Math.min(...known) : null;
  else year = annualValue(parameter, months);
  return [...months, year];
}

const digits = (parameter: TableParameter, value: number) => {
  if (parameter === 'prcp') return !settings.imperial ? 0 : value < 10 ? 2 : 1;
  return parameter === 'tsun' ? 0 : 1;
};

const table = computed(() =>
  ROWS.filter(has).map((parameter) => {
    const row = withYear(parameter);
    const months = row.slice(0, 12).filter((v): v is number => v !== null);
    // Pressure is never near zero: from the lowest to the highest month
    const min = parameter === 'pres' ? Math.min(...months) : 0;
    const span = Math.max(...months) - min || 1;
    const cells = row.map((value, i) => {
      if (value === null) return { text: '–', style: undefined };
      const text = format.number(value, digits(parameter, value));
      if (isTemperature(parameter)) {
        const color = temperatureColor(value, settings.imperial);
        return { text, style: { background: color, color: textColor(color) } };
      }
      // The total of a year has the colour of its average month
      const month = i === 12 && isTotal(parameter) ? value / 12 : value;
      const share = Math.min(1, Math.max(0, (month - min) / span));
      const color = COLORS[parameter as 'prcp' | 'tsun' | 'pres'];
      return { text, style: { background: withAlpha(color, 0.08 + 0.62 * share) } };
    });
    return { key: parameter, label: rowLabel(parameter), unit: unitOf(parameter), cells };
  })
);

const tableNote = computed(() =>
  [
    // Otherwise given at the top
    kpis.value.length ? '' : t('averages', { period: period.value }),
    current.value?.meta.completeness != null
      ? t('climate.completeness', { value: format.percent(current.value.meta.completeness) })
      : ''
  ]
    .filter(Boolean)
    .join(' ')
);
</script>

<style lang="scss" scoped>
.climate-table {
  table {
    width: 100%;
    border-spacing: 2px;
    border-collapse: separate;
    font-size: 0.76rem;
    font-variant-numeric: tabular-nums;
  }

  th {
    padding: 0.3rem 0.1rem;
    color: var(--ms-muted);
    font-weight: 600;
    text-align: center;
    white-space: nowrap;
  }

  // The names stay visible when the table scrolls
  tr > th:first-child {
    position: sticky;
    left: 0;
    z-index: 1;
    min-width: 92px;
    max-width: 120px;
    padding-left: 0;
    background: #fff;
    color: var(--ms-text);
    text-align: left;
    white-space: normal;

    small {
      color: var(--ms-subtle);
      font-weight: 400;
    }
  }

  td {
    min-width: 2.3rem;
    padding: 0.4rem 0.1rem;
    border-radius: 4px;
    color: var(--ms-text);
    text-align: center;
    white-space: nowrap;

    &:last-child {
      font-weight: 650;
    }
  }
}
</style>

<i18n src="./location.i18n.json" />
