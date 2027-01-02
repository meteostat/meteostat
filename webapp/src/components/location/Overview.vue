<template>
  <LoadError v-if="error" :error="error" @retry="retry" />

  <template v-else>
    <!-- Climate normals -->
    <Section
      v-if="!normalsError"
      id="typical"
      first
      :title="t('overview.typical')"
      :subtitle="typical ? t('averages', { period: normalsPeriod }).replace(/\.$/, '') : undefined"
    >
      <template #actions>
        <router-link :to="tabLink('climate')" class="section-link">
          {{ t('overview.openClimate') }}
          <icon :icon="['fas', 'arrow-right']" />
        </router-link>
      </template>
      <Skeleton v-if="!normals" :height="460" />
      <template v-else-if="typical">
        <OlderNormals :period="normals.meta.period" />
        <KpiRow :items="typical" class="section-kpis" />
        <Climograph :normals="normals" :period="normalsPeriod" />
      </template>
      <Placeholder
        v-else
        :visuals="['temperature', 'precipitation']"
        :text="t('missing.normals', { period: normalsPeriod })"
        :alternative="alternative"
      />
    </Section>
    <LoadError v-else-if="!monthlyError" :error="normalsError" @retry="retry" />

    <div class="dash-slot">
      <Ad slot-id="3216865845" />
    </div>

    <LoadError v-if="monthlyError" :error="monthlyError" class="mt-4" @retry="retry" />

    <!-- Last months compared with the normals -->
    <Section v-else id="months" :title="t('overview.last12')" :subtitle="monthsPeriod">
      <template v-if="monthly" #actions>
        <router-link :to="monthsLink" class="section-link">
          {{ t('overview.openHistory') }}
          <icon :icon="['fas', 'arrow-right']" />
        </router-link>
      </template>
      <Skeleton v-if="!monthly" :height="310" />
      <Placeholder v-else-if="!hasTemp && !hasPrcp" :visuals="['difference', 'precipitation']" :text="tempMissing" />
      <template v-else>
        <OlderNormals v-if="unexplained" :period="monthly.meta.normals_period" comparison />
        <KpiRow v-if="monthsKpis.length" :items="monthsKpis" class="section-kpis" />
        <div class="chart-pair">
          <div>
            <h3 class="chart-title">
              {{ tempTitle }}
              <ChartDownload
                v-if="hasTemp"
                :title="tempTitle"
                :period="monthsPeriod"
                :chart="{ type: 'bar', ...tempChart }"
                :series="[monthly, normals]"
              />
            </h3>
            <Chart
              v-if="hasTemp"
              type="bar"
              :data="tempChart.data"
              :options="tempChart.options"
              :height="220"
              :label="tempTitle"
            />
            <Placeholder v-else visuals="difference" :text="tempMissing" />
          </div>
          <div>
            <h3 class="chart-title">
              {{ prcpTitle }}
              <ChartDownload
                v-if="hasPrcp"
                :title="prcpTitle"
                :period="monthsPeriod"
                :chart="prcpImage"
                :series="[monthly, normals]"
              />
              <span v-if="hasPrcp && hasPrcpNormals" class="months-key">{{ t('normal') }}</span>
            </h3>
            <Chart
              v-if="hasPrcp"
              type="bar"
              :data="prcpChart.data"
              :options="prcpChart.options"
              :height="220"
              :label="prcpTitle"
            />
            <Placeholder v-else visuals="precipitation" :text="t('missing.recent')" />
          </div>
        </div>
      </template>
    </Section>

    <!-- Long term: warming stripes and records -->
    <LoadError v-if="historyError" :error="historyError" class="mt-4" @retry="retry" />
    <div v-else class="dash-pair">
      <Section id="stripes" class="stripes-section" :title="t('overview.stripes')">
        <template v-if="stripes.length" #tools>
          <ChartDownload
            :title="t('overview.stripes')"
            :period="change ? stripesLabel : undefined"
            :name="reference?.name"
            :stripes="stripes"
            :series="[history?.annual]"
          />
        </template>
        <template #actions>
          <router-link :to="tabLink('climate-change')" class="section-link">
            {{ t('tabs.climate-change') }}
            <icon :icon="['fas', 'arrow-right']" />
          </router-link>
        </template>
        <Skeleton v-if="!history" :height="170" />
        <template v-else-if="stripes.length">
          <WarmingStripes :stripes="stripes" :label="stripesLabel" :height="120" />
          <p v-if="change || reference" class="chart-note">
            <template v-if="change">{{ stripesLabel }}. </template>
            <ReferenceSource tab="climate-change" />
          </p>
        </template>
        <Placeholder
          v-else
          visuals="stripes"
          :text="t('missing.years')"
          :height="170"
          :alternative="typical ? alternative : null"
          tab="climate-change"
        />
      </Section>

      <Records v-if="history" :monthly="history.monthly.data" :annual="history.annual.data" />
      <Section v-else id="records" :title="t('overview.records')">
        <Skeleton :height="170" />
      </Section>
    </div>

    <!-- Without a reference station the long comparisons need a warning, otherwise it is named below them -->
    <ReferenceNote v-if="!reference" class="long-term-note" />

    <div v-if="typical || hasTemp || hasPrcp" class="dash-slot">
      <Ad slot-id="3216865845" />
    </div>

    <Attribution :series="[monthly, normals, history?.monthly]" />
  </template>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import { endOfMonth, format as formatDate, parseISO, subMonths } from 'date-fns';
import Ad from '~/components/Ad.vue';
import Chart from '~/components/charts/Chart.vue';
import LoadError from '~/components/alerts/LoadError.vue';
import Section from '~/components/dashboard/Section.vue';
import {
  annualValue,
  baselinePeriod,
  known,
  lastCompleteMonth,
  normalValues,
  recentMonths,
  recentChange,
  trimIsolated,
  warmingStripes,
  yearValues,
  type MonthAnomaly
} from '~/utils/climate';
import { fetchAnnual, fetchSeries, type Parameter } from '~/utils/meteostat';
import Attribution from './Attribution.vue';
import ChartDownload from './ChartDownload.vue';
import {
  alignAxis,
  COLORS,
  flatMarkers,
  INTERACTION,
  KPI_ICONS,
  monthAxis,
  temperatureIcon,
  tooltip,
  valueAxis
} from './chart';
import Climograph from './Climograph.vue';
import { climateOptions, useAlternative, useAsync, useComparison, useLocation } from './context';
import { useFormat } from './format';
import KpiRow, { type Kpi } from './KpiRow.vue';
import OlderNormals from './OlderNormals.vue';
import Placeholder from './Placeholder.vue';
import Records from './Records.vue';
import ReferenceNote from './ReferenceNote.vue';
import ReferenceSource from './ReferenceSource.vue';
import Skeleton from './Skeleton.vue';
import { anomalyText, periodLabel } from './text';
import WarmingStripes from './WarmingStripes.vue';

const { t } = useI18n();
const format = useFormat();
const { settings } = format;
const { source, reference, tabLink } = useLocation();

/* Data ----------------------------------------------------------------------- */

/** Months without data at the end are skipped, but older data isn't "recent" */
const MAX_DELAY = 3;

/* Recent months and normals: the location itself */
const monthlyData = useAsync(() => {
  const options = climateOptions(source.value, settings);
  const last = parseISO(`${lastCompleteMonth()}-01`);
  const start = formatDate(subMonths(last, 11 + MAX_DELAY), 'yyyy-MM');
  return fetchSeries('monthly', source.value, { ...options, start, end: lastCompleteMonth(), anomalies: true });
});
const monthly = monthlyData.data;
const monthlyError = monthlyData.error;
const normalsData = useAsync(() => fetchSeries('normals', source.value, climateOptions(source.value, settings)));
const normals = normalsData.data;
const normalsError = normalsData.error;

/* Warming stripes and records: a place's reference station */
const historyData = useComparison((from) => {
  const options = climateOptions(from, settings);
  return Promise.all([fetchSeries('monthly', from, options), fetchAnnual(from, options)]).then(([monthly, annual]) => ({
    monthly,
    annual
  }));
});
const history = historyData.data;
const historyError = historyData.error;

const requests = [monthlyData, normalsData, historyData];
const error = computed(() => (requests.every((request) => request.error.value) ? monthlyError.value : null));
const retry = () => requests.forEach((request) => request.error.value && request.retry());

/* Last months ---------------------------------------------------------------- */

/** The latest month with a temperature or precipitation (YYYY-MM) */
const end = computed<string | null>(() => {
  if (!monthly.value) return null;
  const candidates = recentMonths(monthly.value, 'temp', lastCompleteMonth(), MAX_DELAY);
  const prcp = recentMonths(monthly.value, 'prcp', lastCompleteMonth(), MAX_DELAY);
  return candidates.filter((m, i) => m.value !== null || prcp[i].value !== null).at(-1)?.time ?? null;
});
const monthsOf = (parameter: Parameter): MonthAnomaly[] =>
  monthly.value && end.value ? recentMonths(monthly.value, parameter, end.value) : [];
const tempMonths = computed(() => monthsOf('temp'));
const prcpMonths = computed(() => monthsOf('prcp'));
/** The chart shows differences, so it needs normals as well */
const hasTemp = computed(() => tempMonths.value.some((m) => m.anomaly !== null));
const tempMissing = computed(() =>
  t(tempMonths.value.some((m) => m.value !== null) ? 'missing.comparison' : 'missing.recent')
);
const hasPrcp = computed(() => prcpMonths.value.some((m) => m.value !== null));
const hasPrcpNormals = computed(() => prcpMonths.value.some((m) => m.normal !== null));
/**
 * Compared with normals which the section above doesn't show: it couldn't be loaded, or those of a
 * place come from other stations and another period
 */
const unexplained = computed(() => {
  if (!(normals.value || normalsError.value) || !(hasTemp.value || hasPrcpNormals.value)) return false;
  return !typical.value || normals.value?.meta.period?.end !== monthly.value?.meta.normals_period?.end;
});
const tempTitle = computed(() => t(hasTemp.value ? 'overview.monthsTemp' : '$meteo.temp'));
const prcpTitle = computed(() => t(hasPrcp.value && hasPrcpNormals.value ? 'overview.monthsPrcp' : '$meteo.prcp'));
/** The same key figures as of the typical year, compared with it. Only for twelve complete months */
const monthsKpis = computed<Kpi[]>(() => {
  const year = (parameter: 'temp' | 'prcp' | 'tsun') => {
    const months = monthsOf(parameter);
    return {
      months,
      value: annualValue(
        parameter,
        months.map((m) => m.value)
      ),
      normal: annualValue(
        parameter,
        months.map((m) => m.normal)
      )
    };
  };
  const total = (parameter: 'prcp' | 'tsun', label: string, text: (v: number) => string): Kpi[] => {
    const { value, normal } = year(parameter);
    if (value === null) return [];
    const note = normal ? t('percentOfNormal', { value: format.percent((value / normal) * 100) }) : null;
    return [{ label: t(label), value: text(value), note, icon: KPI_ICONS[parameter], minor: parameter === 'tsun' }];
  };
  const temp = year('temp');
  return [
    ...(temp.value === null
      ? []
      : [
          {
            label: t('climate.annualTemp'),
            value: format.temp(temp.value),
            note: temp.normal === null ? null : t('versusNormal', { value: format.tempDiff(temp.value - temp.normal) }),
            icon: temperatureIcon('half', temp.value, settings.imperial)
          },
          ...extremeMonths(
            temp.months.map((m) => m.value!),
            temp.months[0].month
          )
        ]),
    ...total('prcp', '$meteo.prcp', format.prcp),
    ...total('tsun', '$meteo.sunshine', format.hours)
  ];
});
/** December 2025 – November 2026 */
const monthsPeriod = computed(() => {
  const months = tempMonths.value;
  if (!months.length) return undefined;
  const date = (time: string) => parseISO(`${time.slice(0, 7)}-01`);
  return new Intl.DateTimeFormat(format.locale.value, { month: 'long', year: 'numeric' }).formatRange(
    date(months[0].time),
    date(months.at(-1)!.time)
  );
});
/** The same months in the history */
const monthsLink = computed(() => {
  const months = tempMonths.value;
  if (!months.length) return tabLink('history');
  const last = formatDate(endOfMonth(parseISO(`${months.at(-1)!.time.slice(0, 7)}-01`)), 'yyyy-MM-dd');
  return tabLink('history', { t: `${months[0].time.slice(0, 7)}-01/${last}` });
});

const monthLabels = computed(() => {
  const short = format.monthNames('short');
  return tempMonths.value.map((m, i) =>
    // The first year is left out right before the next one
    (i === 0 && m.month < 12) || m.month === 1 ? [short[m.month - 1], String(m.year)] : short[m.month - 1]
  );
});
const monthsX = () => {
  const narrow = format.monthNames('narrow');
  return monthAxis(tempMonths.value.map((m) => narrow[m.month - 1]));
};

const tempChart = computed(() => {
  const months = tempMonths.value;
  return {
    data: {
      labels: monthLabels.value,
      datasets: [
        {
          data: months.map((m) => m.anomaly),
          backgroundColor: months.map((m) => ((m.anomaly ?? 0) >= 0 ? COLORS.warm : COLORS.cold)),
          borderRadius: 4,
          maxBarThickness: 30
        }
      ]
    },
    options: {
      layout: { autoPadding: false },
      interaction: INTERACTION,
      scales: {
        x: monthsX(),
        y: valueAxis(format.units.value.temp, { afterFit: alignAxis, suggestedMin: -1, suggestedMax: 1 })
      },
      plugins: {
        legend: { display: false },
        tooltip: tooltip(
          (i) => format.month(months[i].time),
          (i) => {
            const { value, normal, anomaly } = months[i];
            if (value === null) return [t('$phrases.noData')];
            return [
              anomaly === null ? null : anomalyText(t, format, anomaly),
              format.temp(value),
              normal === null ? null : t('normalValue', { value: format.temp(normal) })
            ];
          }
        )
      }
    }
  };
});

const prcpChart = computed(() => {
  const months = prcpMonths.value;
  return {
    data: {
      labels: monthLabels.value,
      datasets: [
        flatMarkers(
          t('normal'),
          months.map((m) => m.normal),
          13
        ),
        {
          label: t('$meteo.prcp'),
          data: months.map((m) => m.value),
          backgroundColor: COLORS.prcp,
          borderRadius: 4,
          maxBarThickness: 30
        }
      ]
    },
    options: {
      layout: { autoPadding: false },
      interaction: INTERACTION,
      scales: { x: monthsX(), y: valueAxis(format.units.value.prcp, { afterFit: alignAxis, beginAtZero: true }) },
      plugins: {
        // The key is next to the title
        legend: { display: false },
        tooltip: tooltip(
          (i) => format.month(months[i].time),
          (i) => {
            const { value, normal, percent } = months[i];
            if (value === null) return [t('$phrases.noData')];
            return [
              format.prcp(value),
              percent === null ? null : t('percentOfNormal', { value: format.percent(percent) }),
              normal === null ? null : t('normalValue', { value: format.prcp(normal) })
            ];
          }
        )
      }
    }
  };
});

/** The key next to the title isn't part of the chart */
const prcpImage = computed(() => {
  const { data, options } = prcpChart.value;
  return {
    type: 'bar',
    data,
    options: { ...options, plugins: { ...options.plugins, legend: { display: hasPrcpNormals.value } } }
  };
});

/* Typical year ---------------------------------------------------------------- */

const normalsPeriod = computed(() => {
  const period = normals.value?.meta.period;
  return period ? periodLabel([period.start, period.end]) : '';
});
/** Warmest and coldest month of twelve; `first`: calendar month of the first value */
const extremeMonths = (temp: number[], first = 1): Kpi[] => {
  const kpi = (label: string, icon: 'high' | 'low', value: number): Kpi => {
    const name = format.monthNames('long')[(temp.indexOf(value) + first - 1) % 12];
    return {
      label: t(label),
      value: name.charAt(0).toLocaleUpperCase(format.locale.value) + name.slice(1),
      note: format.temp(value),
      icon: temperatureIcon(icon, value, settings.imperial),
      minor: true
    };
  };
  return [kpi('record.warmestMonth', 'high', Math.max(...temp)), kpi('record.coldestMonth', 'low', Math.min(...temp))];
};
const typical = computed<Kpi[] | null>(() => {
  if (!normals.value?.data.length) return null;
  const rows = normals.value.data;
  const temp = normalValues(rows, 'temp');
  const annualTemp = annualValue('temp', temp);
  const annualPrcp = annualValue('prcp', normalValues(rows, 'prcp'));
  const annualTsun = annualValue('tsun', normalValues(rows, 'tsun'));
  // Normals of a few months don't make a year
  if (annualTemp === null && annualPrcp === null) return null;
  return [
    ...(annualTemp === null
      ? []
      : [
          {
            label: t('climate.annualTemp'),
            value: format.temp(annualTemp),
            note: t('climate.perYearMean'),
            icon: temperatureIcon('half', annualTemp, settings.imperial)
          },
          ...extremeMonths(temp as number[])
        ]),
    ...(annualPrcp === null
      ? []
      : [
          { label: t('$meteo.prcp'), value: format.prcp(annualPrcp), note: t('climate.perYear'), icon: KPI_ICONS.prcp }
        ]),
    ...(annualTsun === null
      ? []
      : [
          {
            label: t('$meteo.sunshine'),
            value: format.hours(annualTsun),
            note: t('climate.perYear'),
            icon: KPI_ICONS.tsun,
            minor: true
          }
        ])
  ];
});

/* Climate change and records -------------------------------------------------- */

const annualTemp = computed(() => trimIsolated(yearValues(history.value?.annual.data ?? [], 'temp')));
const change = computed(() => recentChange(annualTemp.value));
const stripes = computed(() => {
  const baseline = baselinePeriod(annualTemp.value);
  return baseline && known(annualTemp.value).length >= 30 ? warmingStripes(annualTemp.value, baseline) : [];
});
const stripesLabel = computed(() =>
  change.value
    ? t(change.value.change >= 0 ? 'change.warmer' : 'change.colder', {
        recent: periodLabel(change.value.recent),
        baseline: periodLabel(change.value.baseline),
        value: format.temp(Math.abs(change.value.change))
      })
    : t('overview.stripes')
);

/* Short records: a nearby station with a longer one */
const alternative = useAlternative(() => history.value !== null && !stripes.value.length, format.locale.value);
</script>

<style lang="scss" scoped>
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

// Key of the markers in the precipitation chart
.months-key {
  display: inline-flex;
  flex-shrink: 0;
  gap: 0.4rem;
  align-items: center;
  margin-left: auto;
  font-weight: 500;

  &::before {
    content: '';
    width: 16px;
    height: 2px;
    background: rgb(43, 52, 66);
  }
}

// The stripes are as high as the records next to them
.stripes-section {
  @include media-breakpoint-up(lg) {
    display: flex;
    flex-direction: column;

    :deep(.dash-section-body),
    :deep(.warming-stripes) {
      display: flex;
      flex: 1;
      flex-direction: column;
    }

    :deep(.warming-stripes-bars) {
      flex: 1;
    }
  }
}

.long-term-note {
  margin: 1.25rem 0 0;
}
</style>

<i18n src="./location.i18n.json" />
