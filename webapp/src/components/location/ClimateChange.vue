<template>
  <ReferenceNote />
  <LoadError v-if="error" :error="error" @retry="retry" />

  <template v-else-if="!data">
    <Skeleton :height="300" />
    <Skeleton :height="110" class="mt-3" />
    <Skeleton :height="380" class="mt-3" />
  </template>

  <template v-else>
    <!-- Warming stripes -->
    <Section
      id="stripes"
      first
      :title="t('change.stripes')"
      :subtitle="stripes.length ? periodLabel([stripes[0].year, stripes.at(-1)!.year]) : undefined"
    >
      <template v-if="stripes.length" #tools>
        <ChartDownload
          :title="t('change.stripes')"
          :period="stripesText"
          :name="dataName"
          :stripes="stripes"
          :series="[data?.annual]"
        />
      </template>
      <KpiRow v-if="available.length" :items="kpis" class="section-kpis" />
      <Placeholder
        v-if="!stripes.length"
        visuals="stripes"
        :text="t('change.short')"
        :height="200"
        :alternative="alternative"
        tab="climate-change"
      />
      <template v-else>
        <WarmingStripes :stripes="stripes" :label="t('change.stripesLabel', { name: dataName })" :height="200" />
        <p class="chart-note">{{ t('change.stripesNote', { baseline: periodLabel(baseline!) }) }}</p>
      </template>
    </Section>

    <!-- Annual values of one parameter -->
    <Section id="trend" :title="t('change.annual')">
      <template v-if="available.length" #tools>
        <ChartDownload
          :title="trendTitle"
          :period="periodLabel([series[0].year, series.at(-1)!.year])"
          :name="dataName"
          :chart="{ type: 'line', ...annualChart }"
          :series="[data?.annual]"
        />
      </template>
      <template v-if="available.length" #actions>
        <Pills
          v-model="parameter"
          class="d-none d-md-inline-flex"
          :options="parameterOptions"
          :label="t('parameter')"
        />
      </template>
      <Placeholder v-if="!available.length" visuals="lines" :text="t('change.noTrend')" :height="260" />
      <template v-else>
        <Pills v-model="parameter" class="d-md-none mb-3" :options="parameterOptions" :label="t('parameter')" />
        <Chart
          type="line"
          :data="annualChart.data"
          :options="annualChart.options"
          :height="340"
          :label="parameterLabel"
        />
        <p v-if="trendText" class="chart-note">{{ trendText }}</p>
      </template>
    </Section>

    <div class="dash-slot">
      <Ad slot-id="3216865845" />
    </div>

    <div class="dash-pair">
      <!-- Months -->
      <Section v-if="months" id="months" :title="t('change.months')">
        <template #tools>
          <ChartDownload
            :title="t('change.months')"
            :period="monthsText.replace(/\.$/, '')"
            :name="dataName"
            :chart="{ type: 'bar', ...monthsChart }"
            :series="[data?.monthly]"
          />
        </template>
        <Chart
          type="bar"
          :data="monthsChart.data"
          :options="monthsChart.options"
          :height="280"
          :label="t('change.months')"
        />
        <p class="chart-note">
          {{ monthsText }}
        </p>
      </Section>

      <Section v-else-if="!stripes.length" id="months" :title="t('change.months')">
        <Placeholder visuals="difference" :text="t('missing.years')" />
      </Section>

      <!-- Decades -->
      <Section id="decades" :title="t('change.decades')">
        <Placeholder v-if="!stripes.length && decadeRows.length < 2" visuals="table" :text="t('missing.years')" />
        <template v-else>
          <div class="table-responsive">
            <table class="table decades align-middle mb-0">
              <thead>
                <tr>
                  <th scope="col">{{ t('change.decade') }}</th>
                  <th v-for="column in decadeColumns" :key="column.key" scope="col">{{ column.label }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="row in decadeRows" :key="row.start">
                  <th scope="row">
                    {{ row.start }}–{{ row.start + 9 }}
                    <small v-if="row.ongoing">{{ t('change.ongoing') }}</small>
                  </th>
                  <td v-for="cell in row.cells" :key="cell.key">
                    <span class="decade-value">
                      <span v-if="cell.color" class="decade-swatch" :style="{ background: cell.color }" />
                      {{ cell.value }}
                    </span>
                    <small v-if="cell.diff">{{ cell.diff }}</small>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <p class="chart-note">{{ t('change.decadesNote') }}</p>
        </template>
      </Section>
    </div>

    <!-- Interpolated data: explained at the top -->
    <Section v-if="comparison?.station" id="method" :title="t('change.methodTitle')">
      <p class="method">{{ t('change.method') }}</p>
    </Section>

    <div v-if="stripes.length" class="dash-slot">
      <Ad slot-id="3216865845" />
    </div>

    <Attribution :series="[data.annual]" />
  </template>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { useI18n } from 'vue-i18n';
import Ad from '~/components/Ad.vue';
import Chart from '~/components/charts/Chart.vue';
import LoadError from '~/components/alerts/LoadError.vue';
import Section from '~/components/dashboard/Section.vue';
import {
  baselinePeriod,
  covers,
  decades,
  known,
  monthlyMeans,
  movingAverage,
  rankOf,
  recentChange,
  trimIsolated,
  warmingStripes,
  yearValues,
  type Period
} from '~/utils/climate';
import { fetchAnnual, fetchSeries, type Parameter, type Trend } from '~/utils/meteostat';
import Attribution from './Attribution.vue';
import ChartDownload from './ChartDownload.vue';
import { COLORS, INTERACTION, monthAxis, temperatureIcon, tooltip, valueAxis, withAlpha, yearAxis } from './chart';
import { climateOptions, useAlternative, useAsync, useLocation } from './context';
import { useFormat } from './format';
import KpiRow, { type Kpi } from './KpiRow.vue';
import Pills from './Pills.vue';
import Placeholder from './Placeholder.vue';
import ReferenceNote from './ReferenceNote.vue';
import Skeleton from './Skeleton.vue';
import { periodLabel, rankText } from './text';
import WarmingStripes from './WarmingStripes.vue';

const { t } = useI18n();
const format = useFormat();
const { settings } = format;
const { name, comparison, reference } = useLocation();

/** Of the key figure: most of the warming happened since then */
const TREND_START = 1970;
const { data, error, retry } = useAsync(() => {
  const from = comparison.value;
  if (!from) return null;
  const options = climateOptions(from, settings);
  return Promise.all([
    fetchAnnual(from, options),
    fetchSeries('monthly', from, options),
    // Only for a key figure, which is left out without it
    from.station ? fetchAnnual(from, { ...options, start: TREND_START, parameters: ['temp'] }).catch(() => null) : null
  ]).then(([annual, monthly, recent]) => ({ annual, monthly, recentTrend: recent?.meta.trends?.temp }));
});

/** Whose data is shown: the location or a place's reference station */
const dataName = computed(() => reference.value?.name ?? name.value);

const annual = (key: Parameter) => trimIsolated(yearValues(data.value?.annual.data ?? [], key));
const temp = computed(() => annual('temp'));
const baseline = computed(() => baselinePeriod(temp.value));
const change = computed(() => recentChange(temp.value));
const stripes = computed(() =>
  baseline.value && known(temp.value).length >= 30 ? warmingStripes(temp.value, baseline.value) : []
);

/* Short records: a nearby station with a longer one */
const alternative = useAlternative(() => data.value !== null && !stripes.value.length, format.locale.value);

/* Key figures ---------------------------------------------------------------- */

const kpis = computed<Kpi[]>(() => {
  const values = known(temp.value);
  if (!values.length) return [];
  const last = values[values.length - 1].year;
  const trend = data.value?.recentTrend;
  const sorted = [...values].sort((a, b) => b.value - a.value);
  const latest = values[values.length - 1];
  const top = sorted.slice(0, 10).filter((v) => v.year >= last - 19).length;
  const since = change.value;
  return [
    ...(since
      ? [
          {
            label: periodLabel(since.recent),
            value: format.tempDiff(since.change),
            icon: {
              name: `temperature-arrow-${since.change >= 0 ? 'up' : 'down'}`,
              color: since.change >= 0 ? COLORS.warm : COLORS.cold
            },
            note: t('change.versus', { period: periodLabel(since.baseline) })
          }
        ]
      : []),
    ...(trend
      ? [
          {
            // Closed stations: it doesn't go on until today
            label:
              trend.end < new Date().getFullYear() - 1
                ? `${t('change.linearTrend')} ${periodLabel([trend.start, trend.end])}`
                : t('change.trendSince', { year: trend.start }),
            value: format.tempDiff(trend.slope, 2),
            icon: {
              name: 'chart-line',
              color: !trend.significant ? COLORS.normal : trend.slope >= 0 ? COLORS.warm : COLORS.cold
            },
            note: trend.significant ? t('change.perDecade') : t('change.notSignificant')
          }
        ]
      : []),
    {
      label: String(latest.year),
      value: format.temp(latest.value),
      icon: temperatureIcon('half', latest.value, settings.imperial),
      note: rankText(t, rankOf(values, latest.year), 'temp'),
      minor: true
    },
    {
      label: t('record.warmestYear'),
      value: String(sorted[0].year),
      icon: temperatureIcon('high', sorted[0].value, settings.imperial),
      note: format.temp(sorted[0].value)
    },
    // Only says something if there are more years before
    ...(values.length >= 30
      ? [
          {
            label: t('change.top'),
            value: t('change.topValue', { count: top }),
            icon: { name: 'calendar-days', color: COLORS.warm },
            note: t('change.topNote', { from: last - 19, to: last }),
            minor: true
          }
        ]
      : [])
  ];
});

/* Annual chart --------------------------------------------------------------- */

const CHOICES = [
  { key: 'temp', label: () => t('change.mean') },
  { key: 'tmax', label: () => t('change.max') },
  { key: 'tmin', label: () => t('change.min') },
  { key: 'txmx', label: () => t('change.hottest') },
  { key: 'txmn', label: () => t('change.coldest') },
  { key: 'prcp', label: () => t('$meteo.prcp') },
  { key: 'tsun', label: () => t('$meteo.sunshine') }
] as const;
type Choice = (typeof CHOICES)[number]['key'];

const selected = ref<Choice>('temp');
const available = computed(() => CHOICES.filter(({ key }) => known(annual(key)).length >= 20));
const parameterOptions = computed(() => available.value.map(({ key, label }) => ({ value: key, label: label() })));
const parameter = computed<Choice>({
  get: () =>
    available.value.some(({ key }) => key === selected.value) ? selected.value : (available.value[0]?.key ?? 'temp'),
  set: (value) => (selected.value = value)
});
/** Without the parameters next to it, "Average" says nothing */
const trendTitle = computed(() =>
  ['prcp', 'tsun'].includes(parameter.value) ? parameterLabel.value : `${t('$meteo.temp')}: ${parameterLabel.value}`
);
const parameterLabel = computed(() => CHOICES.find(({ key }) => key === parameter.value)!.label());

const series = computed(() => {
  const values = annual(parameter.value);
  return parameter.value === 'tsun'
    ? values.map((v) => ({ ...v, value: v.value === null ? null : v.value / 60 }))
    : values;
});
const trend = computed(() => data.value?.annual.meta.trends?.[parameter.value]);
/** Sunshine is given in minutes, but shown in hours */
const factor = computed(() => (parameter.value === 'tsun' ? 1 / 60 : 1));
const LINE_COLORS: Record<Choice, string> = {
  temp: COLORS.warm,
  tmax: COLORS.tmax,
  tmin: COLORS.tmin,
  txmx: COLORS.tmax,
  txmn: COLORS.tmin,
  prcp: COLORS.prcpDark,
  tsun: COLORS.tsun
};
const isTemperature = computed(() => !['prcp', 'tsun'].includes(parameter.value));
const unit = computed(() =>
  isTemperature.value ? format.units.value.temp : format.units.value[parameter.value as 'prcp' | 'tsun']
);
const valueText = (value: number) =>
  isTemperature.value
    ? format.temp(value)
    : parameter.value === 'prcp'
      ? format.prcp(value)
      : `${format.number(value, 0)} h`;

const trendAt = ({ start, end, start_value, end_value }: Trend, year: number) =>
  start_value + ((end_value - start_value) * (year - start)) / (end - start);

const annualChart = computed(() => {
  const values = series.value;
  const color = LINE_COLORS[parameter.value];
  const smooth = movingAverage(values);
  const line = trend.value;
  return {
    data: {
      labels: values.map((v) => String(v.year)),
      datasets: [
        {
          label: t('change.movingAverage'),
          data: smooth,
          borderColor: color,
          backgroundColor: color,
          borderWidth: 3,
          pointRadius: 0,
          pointHoverRadius: 0,
          tension: 0.3
        },
        ...(line?.significant
          ? [
              {
                label: t('change.linearTrend'),
                data: values.map((v) =>
                  v.year >= line.start && v.year <= line.end ? trendAt(line, v.year) * factor.value : null
                ),
                borderColor: 'rgb(43,52,66)',
                backgroundColor: 'rgb(43,52,66)',
                borderWidth: 1.5,
                borderDash: [6, 5],
                pointRadius: 0,
                pointHoverRadius: 0
              }
            ]
          : []),
        {
          label: t('change.year'),
          data: values.map((v) => v.value),
          borderColor: withAlpha(color, 0.3),
          backgroundColor: withAlpha(color, 0.45),
          borderWidth: 1,
          pointRadius: values.length > 120 ? 1.5 : 2.5,
          pointHoverRadius: 5,
          pointBorderWidth: 0
        }
      ]
    },
    options: {
      interaction: INTERACTION,
      scales: { x: yearAxis(values.map((v) => v.year)), y: valueAxis(unit.value) },
      plugins: {
        tooltip: tooltip(
          (i) => String(values[i].year),
          (i) => [
            values[i].value === null ? t('$phrases.noData') : `${parameterLabel.value}: ${valueText(values[i].value!)}`,
            smooth[i] === null ? null : `${t('change.movingAverage')}: ${valueText(smooth[i]!)}`
          ]
        )
      }
    }
  };
});

const trendText = computed(() => {
  const line = trend.value;
  if (!data.value) return '';
  if (!line) return t(comparison.value?.station ? 'change.noTrend' : 'change.noTrendInterpolated');
  const period = periodLabel([line.start, line.end]);
  const slope = line.slope * factor.value;
  if (!line.significant) return t('change.noClearTrend', { period });
  const value = isTemperature.value
    ? format.tempDiff(slope, 2)
    : parameter.value === 'prcp'
      ? format.prcpDiff(slope)
      : `${format.signed(slope, 0)} h`;
  return t('change.trendText', { period, value });
});

/* Months ---------------------------------------------------------------------- */

const months = computed(() => {
  const last = temp.value.at(-1)?.year;
  if (!data.value || !baseline.value || !last) return null;
  // As many years as possible after the reference period, at most 30
  const recent: Period = [Math.max(baseline.value[1] + 1, last - 29), last];
  if (recent[1] - recent[0] < 9 || !covers(temp.value, recent)) return null;
  const rows = data.value.monthly.data;
  const [now, before] = [monthlyMeans(rows, 'temp', recent), monthlyMeans(rows, 'temp', baseline.value)];
  const differences = now.map((v, i) => (v === null || before[i] === null ? null : v - before[i]!));
  return differences.some((v) => v !== null) ? { recent, baseline: baseline.value, now, before, differences } : null;
});

const monthsChart = computed(() => {
  const { differences, now, before, recent, baseline } = months.value!;
  const names = format.monthNames('long');
  return {
    data: {
      labels: format.monthNames('short'),
      datasets: [
        {
          data: differences,
          backgroundColor: differences.map((v) => ((v ?? 0) >= 0 ? COLORS.warm : COLORS.cold)),
          borderRadius: 4,
          maxBarThickness: 34
        }
      ]
    },
    options: {
      interaction: INTERACTION,
      scales: {
        x: monthAxis(format.monthNames('narrow')),
        y: valueAxis(format.units.value.temp, { suggestedMin: 0, suggestedMax: 1 })
      },
      plugins: {
        legend: { display: false },
        tooltip: tooltip(
          (i) => names[i],
          (i) =>
            differences[i] === null
              ? [t('$phrases.noData')]
              : [
                  format.tempDiff(differences[i]!),
                  `${periodLabel(recent)}: ${format.temp(now[i]!)}`,
                  `${periodLabel(baseline)}: ${format.temp(before[i]!)}`
                ]
        )
      }
    }
  };
});

/* Decades --------------------------------------------------------------------- */

const decadeColumns = computed(() =>
  [
    { key: 'temp' as const, label: t('$meteo.temp') },
    { key: 'prcp' as const, label: t('$meteo.prcp') },
    { key: 'tsun' as const, label: t('$meteo.sunshine') }
  ]
    .map((column) => ({ ...column, decades: decades(annual(column.key)) }))
    .filter((column) => column.decades.some((d) => d.value !== null))
);
const decadeRows = computed(() => {
  // Precipitation or sunshine may have been measured longer than temperature
  const all = new Map(decadeColumns.value.flatMap(({ decades }) => decades.map((d) => [d.start, d.ongoing] as const)));
  return [...all]
    .sort(([a], [b]) => a - b)
    .map(([start, ongoing]) => ({
      start,
      ongoing,
      cells: decadeColumns.value.map(({ key, decades }) => {
        const value = decades.find((d) => d.start === start)?.value ?? null;
        const before = decades.find((d) => d.start === start - 10)?.value ?? null;
        const text = { temp: format.temp, prcp: (v: number) => format.prcp(v), tsun: format.hours }[key];
        const diff = {
          temp: format.tempDiff,
          prcp: (v: number) => `${format.signed(v, settings.imperial ? 1 : 0)} ${format.units.value.prcp}`,
          tsun: (v: number) => `${format.signed(v / 60, 0)} h`
        }[key];
        return {
          key,
          value: value === null ? '–' : text(value),
          diff: value === null || before === null ? null : diff(value - before),
          color: key === 'temp' && value !== null ? decadeColor(value) : null
        };
      })
    }))
    .reverse();
});
/** Same colours as the stripes */
const decadeColor = (value: number) =>
  baseline.value ? warmingStripes([...temp.value, { year: 9999, value }], baseline.value).at(-1)!.color : null;

/* Texts for images -------------------------------------------------------------- */

const stripesText = computed(() =>
  change.value
    ? t(change.value.change >= 0 ? 'change.warmer' : 'change.colder', {
        recent: periodLabel(change.value.recent),
        baseline: periodLabel(change.value.baseline),
        value: format.temp(Math.abs(change.value.change))
      })
    : undefined
);
const monthsText = computed(() =>
  months.value
    ? t('change.monthsNote', { recent: periodLabel(months.value.recent), baseline: periodLabel(months.value.baseline) })
    : ''
);
</script>

<style lang="scss" scoped>
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

.decades {
  font-size: 0.875rem;
  font-variant-numeric: tabular-nums;

  th {
    color: var(--ms-ink);
    font-weight: 600;
    white-space: nowrap;
  }

  thead th {
    color: var(--ms-muted);
    font-size: 0.8rem;
  }

  small {
    margin-left: 0.4rem;
    color: var(--ms-muted);
    font-size: 0.78rem;
    font-weight: 400;
    white-space: nowrap;
  }

  // Little room for the changes: next to the months, and on phones
  @mixin stacked {
    small {
      display: block;
      margin-left: 0;
    }
  }

  @include media-breakpoint-between(lg, xl) {
    @include stacked;
  }

  @include media-breakpoint-down(sm) {
    font-size: 0.8rem;

    th,
    td {
      padding-right: 0.2rem;
      padding-left: 0.2rem;
      vertical-align: top;
    }

    @include stacked;
  }

  // Aligned with the rest of the section
  tr > :first-child {
    padding-left: 0;
  }

  tbody tr:last-child > * {
    border-bottom: 0;
  }
}

.decade-value {
  display: inline-flex;
  gap: 0.5rem;
  align-items: center;
  white-space: nowrap;
}

.decade-swatch {
  width: 12px;
  height: 12px;
  border-radius: 3px;
}

.method {
  margin: 0;
  color: var(--ms-muted);
  font-size: 0.875rem;
  line-height: 1.6;
}
</style>

<i18n src="./location.i18n.json" />
