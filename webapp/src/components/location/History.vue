<template>
  <!-- Date range, resolution, view -->
  <div class="history-toolbar">
    <select
      class="form-select history-select"
      :value="resolution"
      :aria-label="t('history.resolution')"
      @change="setResolution(($event.target as HTMLSelectElement).value as Resolution)"
    >
      <option v-for="option in resolutionOptions" :key="option.value" :value="option.value">{{ option.label }}</option>
    </select>
    <Pills
      :model-value="resolution"
      :options="resolutionOptions"
      :label="t('history.resolution')"
      class="history-resolution"
      @update:model-value="setResolution"
    />
    <HistoryRange
      :range="range"
      :resolution="resolution"
      :available="available"
      :latest="defaultOf(resolution)"
      @change="setRange"
    />
    <div class="history-actions">
      <Pills
        class="history-views"
        :model-value="view"
        :options="viewOptions"
        :label="t('history.view')"
        @update:model-value="setView"
      />
      <!-- Phones: only the other view; the export is next to the table -->
      <button
        v-for="other in viewOptions.filter(({ value }) => value !== view)"
        :key="other.value"
        type="button"
        class="history-view"
        :aria-label="other.label"
        :title="other.label"
        @click="setView(other.value)"
      >
        <icon :icon="['fas', other.icon]" />
      </button>
      <ExportMenu
        class="history-export"
        :rows="rows ?? []"
        :parameters="exported"
        :meta="data && data.meta"
        :resolution="resolution"
        :timezone="zone"
      />
    </div>
  </div>

  <slot v-if="stations.length" name="notice" :sources="stations" />

  <LoadError v-if="error" :error="error" class="mt-3" @retry="retry" />

  <template v-else-if="!rows">
    <Skeleton :height="100" class="mt-3" />
    <Skeleton v-for="i in 3" :key="i" :height="340" class="mt-3" />
  </template>

  <template v-else>
    <OlderNormals v-if="compared" :period="data?.meta.normals_period" comparison />

    <!-- Key figures -->
    <KpiRow v-if="kpis.length" :items="kpis" class="history-kpis" />
    <p v-if="hasForecast || hasModel" class="history-origin">
      <span v-if="hasModel"><i :style="{ background: MODEL_COLOR }" />{{ t('history.model') }}.</span>
      <span v-if="hasForecast">{{ t('history.forecast') }}</span>
    </p>

    <Section v-if="view === 'table'" id="table" :title="t(`history.${resolution}`)">
      <template #actions>
        <ExportMenu
          class="d-md-none"
          :rows="rows ?? []"
          :parameters="exported"
          :meta="data && data.meta"
          :resolution="resolution"
          :timezone="zone"
        />
      </template>
      <HistoryTable
        v-if="hasData"
        :rows="rows"
        :columns="columns"
        :time-label="timeLabel"
        :time-title="t(resolution === 'hourly' ? '$params.time' : '$params.date')"
        :conditions="has('coco')"
        :source-text="sourceText"
        :highlighted="highlighted"
      />
      <Placeholder v-else visuals="table" :height="300" :title="t('history.empty')" :text="emptyText">
        <EmptyActions />
      </Placeholder>
    </Section>

    <!-- The main charts take the full width, the others are next to each other -->
    <template v-else>
      <template v-for="group in groups" :key="group[0].id">
        <div :class="{ 'dash-pair': group.length > 1 }">
          <Section v-for="chart in group" :id="chart.id" :key="chart.id" :title="chart.title">
            <template v-if="!chart.missing" #tools>
              <ChartDownload
                :title="chart.title"
                :period="rangeLabel(range, resolution, format.locale.value)"
                :chart="{ type: chart.type, data: chart.data, options: chart.options }"
                :series="[data]"
                :shaded="chart.options.plugins.bands.rows.some(Boolean) ? t('history.model') : undefined"
              />
            </template>
            <template v-if="chart.id === 'prcp' && resolution !== 'hourly' && !chart.missing" #actions>
              <Pills v-model="prcpMode" :options="prcpOptions" :label="t('$meteo.prcp')" />
            </template>
            <Placeholder
              v-if="chart.missing"
              :visuals="chart.type === 'bar' ? 'precipitation' : 'lines'"
              :height="chart.height"
              :title="t('history.empty')"
              :text="chart.missing"
            >
              <EmptyActions v-if="!hasData && chart.id === 'temp'" />
            </Placeholder>
            <Chart
              v-else
              :type="chart.type"
              :data="chart.data"
              :options="chart.options"
              :height="chart.height"
              :label="chart.title"
            />
          </Section>
        </div>
        <div v-if="group[0].id === 'prcp'" class="dash-slot">
          <Ad slot-id="3216865845" />
        </div>
      </template>
    </template>

    <div v-if="hasData" class="dash-slot">
      <Ad slot-id="3216865845" />
    </div>

    <Attribution :series="[data]" />
  </template>
</template>

<script setup lang="ts">
import { computed, h, onMounted, ref } from 'vue';
import { useI18n } from 'vue-i18n';
import { useRoute, useRouter } from 'vue-router';
import { parseISO } from 'date-fns';
import Ad from '~/components/Ad.vue';
import Chart from '~/components/charts/Chart.vue';
import { wrapText } from '~/components/charts/image';
import LoadError from '~/components/alerts/LoadError.vue';
import Section from '~/components/dashboard/Section.vue';
import { fetchInventory, fetchSeries, type Parameter, type Row } from '~/utils/meteostat';
import { inventoryRange, isModel, observedRange, providerName, providersOf } from '~/utils/inventory';
import Attribution from './Attribution.vue';
import ChartDownload from './ChartDownload.vue';
import {
  COLORS,
  flatMarkers,
  INTERACTION,
  KPI_ICONS,
  temperatureIcon,
  tooltip,
  valueAxis,
  withAlpha,
  MODEL_COLOR
} from './chart';
import { useAsync, useLocation } from './context';
import ExportMenu from './ExportMenu.vue';
import { useFormat } from './format';
import {
  accumulate,
  columnValues,
  compassIndex,
  comparison,
  defaultRange,
  fillGaps,
  hasValues,
  isAllowed,
  isoDate,
  parseRange,
  rangeLabel,
  rangeQuery,
  resolutionOf,
  RESOLUTIONS,
  rowNormals,
  sameRange,
  summarize,
  timeTicks,
  type DateRange,
  type Resolution
} from './history';
import HistoryRange from './HistoryRange.vue';
import HistoryTable, { type TableColumn } from './HistoryTable.vue';
import { iconsReady, loadIcons, weatherIcons, windArrows } from './icons';
import KpiRow, { type Kpi } from './KpiRow.vue';
import Pills from './Pills.vue';
import OlderNormals from './OlderNormals.vue';
import Placeholder from './Placeholder.vue';
import Skeleton from './Skeleton.vue';
import { periodLabel } from './text';

const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const format = useFormat();
const { settings, units } = format;
const { source, timezone } = useLocation();

/* Range, resolution and view are kept in the URL ------------------------------ */

const today = new Date();

/** Stations: the periods with data */
const inventory = useAsync(() => (source.value.station ? fetchInventory(source.value.station) : Promise.resolve([])));
const periods = computed(() => {
  const rows = inventory.data.value ?? [];
  const [hourly, daily, monthly] = (['hourly', 'daily', 'monthly'] as const).map((key) => inventoryRange(rows, key));
  return { hourly, daily, monthly, annual: monthly };
});
const available = computed(() => {
  const ranges = Object.values(periods.value).filter((period) => period !== null);
  if (!ranges.length) return null;
  return {
    start: ranges.map((r) => r.start).sort()[0],
    end: ranges
      .map((r) => r.end)
      .sort()
      .at(-1)!
  };
});
/** The last days, months or years; stations without data in this period: their last data */
const defaultOf = (value: Resolution): DateRange => {
  const last = (periods.value[value] ?? available.value)?.end;
  return defaultRange(value, last ? parseISO(last) : null, today);
};

const period = computed(() => route.query.t);
/** Stays the same object when another part of the URL changes */
const fromQuery = computed(() => parseRange(period.value));
/** Known as soon as the URL has a range or the inventory is loaded */
const ready = computed(() => fromQuery.value !== null || !inventory.loading.value);
/** Hours, if there are recent ones */
const defaultResolution = computed<Resolution>(() => {
  const { hourly } = periods.value;
  const current = hourly ? parseISO(hourly.end) >= defaultRange('hourly', null, today).start : !available.value;
  return current ? 'hourly' : 'daily';
});
const resolution = computed<Resolution>(() => {
  if (fromQuery.value) return resolutionOf(route.query.r, fromQuery.value);
  return RESOLUTIONS.find((value) => value === route.query.r) ?? defaultResolution.value;
});
const range = computed<DateRange>(() => fromQuery.value ?? defaultOf(resolution.value));
const isDefault = computed(() => sameRange(range.value, defaultOf(resolution.value)));
const view = computed(() => (route.query.view === 'table' ? 'table' : 'charts'));

/** The default period isn't part of the URL: such a link always shows the latest data */
const show = (next: DateRange, value?: Resolution) =>
  router.push({
    query: { ...route.query, r: value, t: value && sameRange(next, defaultOf(value)) ? undefined : rangeQuery(next) }
  });
/** A resolution which doesn't suit the new range is dropped */
const setRange = (next: DateRange) => show(next, isAllowed(resolution.value, next) ? resolution.value : undefined);
/** Every resolution starts with its default period */
const setResolution = (value: Resolution) => show(defaultOf(value), value);
const setView = (value: string) =>
  router.replace({ query: { ...route.query, view: value === 'table' ? 'table' : undefined } });

const resolutionOptions = computed(() => RESOLUTIONS.map((value) => ({ value, label: t(`history.${value}`) })));
const viewOptions = computed(() => [
  { value: 'charts', label: t('history.charts'), icon: 'chart-line' },
  { value: 'table', label: t('history.table'), icon: 'table' }
]);

/* Data ------------------------------------------------------------------------- */

const options = computed(() => ({ imperial: settings.imperial, model: settings.model }));
/** Time zone of the hours */
const zone = computed(() => (resolution.value === 'hourly' ? ((settings.timezone ? timezone : null) ?? 'UTC') : null));
const HOURLY: Parameter[] = [
  'temp',
  'dwpt',
  'rhum',
  'prcp',
  'snwd',
  'wdir',
  'wspd',
  'wpgt',
  'pres',
  'tsun',
  'cldc',
  'coco'
];
const { data, error, retry } = useAsync((signal) => {
  if (!ready.value) return null;
  // Months are requested as YYYY-MM, years as YYYY
  const length = { hourly: 10, daily: 10, monthly: 7, annual: 4 }[resolution.value];
  const [start, end] = [range.value.start, range.value.end].map((date) => isoDate(date).slice(0, length));
  return fetchSeries(
    resolution.value,
    source.value,
    {
      ...options.value,
      start,
      end,
      // The dew point isn't part of the defaults
      parameters: resolution.value === 'hourly' ? HOURLY : undefined,
      anomalies: true,
      sources: true,
      timezone: zone.value
    },
    signal
  );
});

const stations = computed(() => data.value?.meta.stations ?? []);
const rows = computed<Row[] | null>(() => data.value && fillGaps(data.value.data, resolution.value, range.value));
const COLUMNS: Parameter[] = [
  'coco',
  'temp',
  'dwpt',
  'tmin',
  'tmax',
  'txmn',
  'txmx',
  'rhum',
  'prcp',
  'snwd',
  'wdir',
  'wspd',
  'wpgt',
  'pres',
  'tsun',
  'cldc'
];
const present = computed(() => COLUMNS.filter((key) => hasValues(rows.value ?? [], key)));
const has = (key: Parameter) => present.value.includes(key);
const hasData = computed(() => present.value.length > 0);
/** Any value is compared with what's normal */
const compared = computed(() => (['temp', 'prcp'] as const).some((key) => comparison(rows.value ?? [], key)));
const hasForecast = computed(() => {
  const now = isoDate(today);
  return !isLong.value && (rows.value ?? []).some((row) => row.time.slice(0, 10) > now);
});

/** Where the values of a row come from */
const providersAt = (row: Row, keys: Parameter[]) =>
  providersOf(keys.map((key) => (row[key] == null ? null : row.sources?.[key])));
const sourceText = (providers: string[]) => {
  // Names aren't split between two lines
  const names = providers.map((id) => providerName(id).replace(/ /g, '\u00a0'));
  return `${t('history.source')}: ${names.join(', ')}`;
};
/** Only for stations: interpolated values nearly always include some model data */
const highlighted = (row: Row, keys: Parameter[]) =>
  source.value.station !== null && providersAt(row, keys).some(isModel);
const hasModel = computed(() => (rows.value ?? []).some((row) => highlighted(row, present.value)));

/** Months or years */
const isLong = computed(() => resolution.value === 'monthly' || resolution.value === 'annual');

/* Text ------------------------------------------------------------------------- */

const date = (options: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat(format.locale.value, { ...options, timeZone: 'UTC' });
const formatters = computed(() => ({
  hourly: date({ day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }),
  daily: date({ weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' }),
  monthly: date({ month: 'long', year: 'numeric' }),
  annual: date({ year: 'numeric' }),
  hour: date({ hour: '2-digit', minute: '2-digit' }),
  day: date({ day: 'numeric', month: 'short' }),
  month: date({ month: 'short' }),
  year: date({ year: 'numeric' })
}));
/** Times are local without an offset: read and written in UTC */
const parse = (time: string) =>
  new Date(
    time.length === 4
      ? `${time}-01-01T00:00:00Z`
      : time.length === 7
        ? `${time}-01T00:00:00Z`
        : time.length === 10
          ? `${time}T00:00:00Z`
          : `${time}:00Z`
  );
const timeLabel = (time: string) => formatters.value[resolution.value].format(parse(time));

/* Missing data ------------------------------------------------------------------- */

const availableText = ({ start, end }: { start: string; end: string }) =>
  t('history.available', { start: format.day(start), end: format.day(end) });
const emptyText = computed(() => (available.value ? availableText(available.value) : t('history.emptyHint')));

/** Why there's no chart: the station never measures this, only at other times, or not enough */
function missingText(key: Parameter): string {
  if (!hasData.value && key === 'temp') return emptyText.value;
  const list = inventory.data.value ?? [];
  if (!source.value.station || !list.length) return t('history.missing');
  const measured = observedRange(list.filter(({ parameter }) => parameter === key));
  if (!measured) return t('history.notMeasured');
  const overlaps = measured.start <= isoDate(range.value.end) && measured.end >= isoDate(range.value.start);
  return overlaps ? t('history.missing') : availableText(measured);
}

/** Ways out of a period without any data */
const EmptyActions = () =>
  h('div', { class: 'history-empty-actions' }, [
    isDefault.value
      ? null
      : h(
          'button',
          { type: 'button', class: 'btn btn-primary btn-sm', onClick: () => setRange(defaultOf(resolution.value)) },
          t('history.latest')
        ),
    settings.model
      ? null
      : h(
          'button',
          {
            type: 'button',
            class: 'btn btn-light btn-sm',
            'data-bs-toggle': 'offcanvas',
            'data-bs-target': '#settingsSidebar'
          },
          t('settings')
        )
  ]);

/* Key figures -------------------------------------------------------------------- */

const kpis = computed<Kpi[]>(() => {
  const list = rows.value ?? [];
  const result: Kpi[] = [];
  const [low, high]: Parameter[] =
    resolution.value === 'hourly'
      ? ['temp', 'temp']
      : resolution.value === 'daily'
        ? ['tmin', 'tmax']
        : ['txmn', 'txmx'];

  const temp = summarize(list, 'temp');
  if (temp) {
    const compared = comparison(list, 'temp');
    const anomaly = compared && compared.value - compared.normal;
    // Interpolated data and its normals may come from different stations: no exact difference
    const exact = source.value.station !== null;
    result.push({
      label: t('$params.tavg'),
      value: format.temp(temp.mean),
      icon: temperatureIcon('half', temp.mean, settings.imperial),
      note:
        compared && anomaly !== null
          ? exact
            ? t('versusNormal', { value: format.tempDiff(anomaly) })
            : t('normalValue', { value: format.temp(compared.normal) })
          : null
    });
  }
  const max = summarize(list, high);
  if (max)
    result.push({
      label: t('record.hottest'),
      value: format.temp(max.max.value),
      icon: temperatureIcon('high', max.max.value, settings.imperial),
      note: timeLabel(max.max.time),
      minor: true
    });
  const min = summarize(list, low);
  if (min)
    result.push({
      label: t('record.coldest'),
      value: format.temp(min.min.value),
      icon: temperatureIcon('low', min.min.value, settings.imperial),
      note: timeLabel(min.min.time),
      minor: true
    });
  const prcp = summarize(list, 'prcp');
  if (prcp) {
    const compared = comparison(list, 'prcp');
    // A share of a few days says little
    const percent =
      compared && compared.normal > 0 && (isLong.value || list.length >= 14) && resolution.value !== 'hourly'
        ? (compared.value / compared.normal) * 100
        : null;
    // The total of decades says nothing
    if (resolution.value === 'annual') {
      result.push({
        label: t('$meteo.prcp'),
        value: format.prcp(prcp.mean),
        icon: KPI_ICONS.prcp,
        note: t('climate.perYear')
      });
    } else
      result.push({
        label: t('$params.prcp'),
        value: format.prcp(prcp.sum),
        icon: KPI_ICONS.prcp,
        note: percent === null ? null : t('percentOfNormal', { value: format.percent(percent) })
      });
  }
  const tsun = summarize(list, 'tsun');
  if (tsun) {
    const annual = resolution.value === 'annual';
    result.push({
      label: t('$meteo.sunshine'),
      icon: KPI_ICONS.tsun,
      minor: true,
      value: format.hours(annual ? tsun.mean : tsun.sum),
      note: annual ? t('climate.perYear') : null
    });
  }
  const gust = summarize(list, 'wpgt');
  if (gust) {
    result.push({
      label: t('$params.wpgt'),
      icon: KPI_ICONS.wind,
      value: `${format.number(gust.max.value, 0)} ${units.value.wspd}`,
      note: timeLabel(gust.max.time),
      minor: true
    });
  }
  const snow = summarize(list, 'snwd');
  if (snow && snow.max.value > 0) {
    result.push({
      label: t('history.maxSnow'),
      icon: KPI_ICONS.snow,
      value: `${format.number(snow.max.value, snowDigits.value)} ${snowUnit.value}`,
      note: timeLabel(snow.max.time),
      minor: true
    });
  }
  return result;
});

/* Charts --------------------------------------------------------------------------- */

const snowUnit = computed(() => data.value?.meta.units.snwd ?? 'cm');
const snowDigits = computed(() => (settings.imperial ? 1 : 0));
const prcpMode = ref<'values' | 'total'>('values');
const prcpOptions = computed(() => [
  { value: 'values', label: t('history.amount') },
  { value: 'total', label: t('history.accumulated') }
]);

/** Height of the charts next to each other */
const SMALL = 230;
const NORMAL_LINE = { borderDash: [5, 4], borderWidth: 1.5 };

onMounted(loadIcons);

interface ChartConfig {
  id: string;
  title: string;
  type: 'line' | 'bar';
  height: number;
  data?: any;
  options?: any;
  /** Without data: the reason, shown on a placeholder */
  missing?: string;
}

const charts = computed<ChartConfig[]>(() => {
  const list = rows.value ?? [];
  const times = list.map((row) => row.time);
  const dense = list.length > 62;

  /** Labels at round positions, as many as fit */
  const labels = new Map<number, string>();
  const x = {
    type: 'category',
    offset: true,
    title: { display: false },
    grid: { display: false },
    afterBuildTicks(axis: any) {
      const ticks = timeTicks(
        times,
        resolution.value,
        axis.chart.width < 520 ? 5 : resolution.value === 'monthly' ? 12 : 9
      );
      labels.clear();
      for (const { index, kind } of ticks) {
        // January shows the year
        const isYear = kind === 'month' && times[index].slice(5, 7) === '01';
        labels.set(index, formatters.value[isYear ? 'year' : kind].format(parse(times[index])));
      }
      axis.ticks = ticks.map(({ index }) => ({ value: index }));
    },
    ticks: { autoSkip: false, maxRotation: 0, padding: 8, callback: (value: number) => labels.get(value) ?? '' }
  };
  /** With room for a row of icons above the labels */
  const xWithIcons = { ...x, ticks: { ...x.ticks, padding: 30 } };
  const axes = (unit: string, options: Record<string, unknown> = {}) => ({
    x,
    y: valueAxis(unit, {
      ...options,
      // The same width in all charts, so that their times line up
      afterFit: (axis: any) => {
        axis.width = 66;
      }
    })
  });
  const line = (label: string, values: Array<number | null>, color: string, options: Record<string, unknown> = {}) => ({
    type: 'line',
    label,
    data: values,
    borderColor: color,
    backgroundColor: color,
    borderWidth: 2,
    // Single values between gaps would be invisible without a point
    pointRadius: values.map((v, i) =>
      v !== null && (values[i - 1] ?? null) === null && (values[i + 1] ?? null) === null ? 2.5 : 0
    ),
    pointHoverRadius: 4,
    ...options
  });
  const bar = (label: string, values: Array<number | null>, color: string) => ({
    label,
    data: values,
    backgroundColor: color,
    borderRadius: dense ? 0 : 4,
    barPercentage: dense ? 1 : 0.8,
    categoryPercentage: dense ? 1 : 0.9
  });
  const tip = (keys: Parameter[], lines: Array<[string, Array<number | null>, (v: number) => string]>) =>
    tooltip(
      (i) => timeLabel(times[i]),
      (i) => {
        const text = lines.map(([label, values, print]) =>
          values[i] == null ? null : `${label}: ${print(values[i]!)}`
        );
        if (text.every((line) => line === null)) return [t('$phrases.noData')];
        const providers = providersAt(list[i], keys);
        // Tooltips don't wrap by themselves
        return [...text, ...(providers.length ? wrapText(sourceText(providers), 38, (part) => part.length) : [])];
      }
    );
  /** Highlights rows with model data */
  const bands = (keys: Parameter[]) => ({
    rows: list.map((row) => highlighted(row, keys)),
    color: MODEL_COLOR
  });
  const print = (unit: string, digits: number) => (v: number) => `${format.number(v, digits)} ${unit}`;
  const result: ChartConfig[] = [];

  const period = data.value?.meta.normals_period;
  const normalLabel = period ? `${t('normal')} (${periodLabel([period.start, period.end])})` : t('normal');

  /* Temperature: mean, daily range and what is normal */
  if (has('temp') || has('tmax') || has('tmin')) {
    const temp = columnValues(list, 'temp');
    const datasets: any[] = [];
    const lines: Array<[string, Array<number | null>, (v: number) => string]> = [];
    const print = (v: number) => format.temp(v);
    const meanLabel = t(resolution.value === 'hourly' ? '$params.temp' : '$params.tavg');
    datasets.push(line(meanLabel, temp, COLORS.temp));
    if (has('tmax') || has('tmin')) {
      const [tmax, tmin] = [columnValues(list, 'tmax'), columnValues(list, 'tmin')];
      const width = dense ? 1 : 1.5;
      datasets.push(
        line(t('$params.tmax'), tmax, COLORS.tmax, {
          borderWidth: width,
          fill: '+1',
          backgroundColor: 'rgba(134,147,165,0.16)',
          pointBackgroundColor: COLORS.tmax
        }),
        line(t('$params.tmin'), tmin, COLORS.tmin, { borderWidth: width })
      );
      lines.push([t('$params.tmax'), tmax, print], [meanLabel, temp, print], [t('$params.tmin'), tmin, print]);
    } else lines.push([meanLabel, temp, print]);
    if (resolution.value === 'hourly' && hasValues(list, 'dwpt')) {
      const dew = columnValues(list, 'dwpt');
      datasets.push(line(t('$params.dwpt'), dew, COLORS.prcpDark, { borderWidth: 1.5 }));
      lines.push([t('$params.dwpt'), dew, print]);
    }
    // The normal of a day says little about its hours
    const normal =
      resolution.value === 'hourly' ? [] : rowNormals(list, 'temp', resolution.value, data.value?.meta.normals);
    if (normal.some((v) => v !== null)) {
      datasets.push(line(normalLabel, normal, COLORS.normal, { ...NORMAL_LINE, pointHoverRadius: 0 }));
      lines.push([t('normal'), normal, print]);
    }
    const coco = resolution.value === 'hourly' && has('coco') ? columnValues(list, 'coco') : null;
    if (coco) lines.push([t('$meteo.weather'), coco, (v) => (v >= 1 && v <= 27 ? t(`conditions.${v}`) : '–')]);
    result.push({
      id: 'temp',
      title: t('$meteo.temp'),
      type: 'line',
      height: 330,
      data: { labels: times, datasets },
      options: {
        interaction: INTERACTION,
        scales: { ...axes(units.value.temp), ...(coco ? { x: xWithIcons } : {}) },
        plugins: {
          legend: { labels: { generateLabels: legendLabels } },
          tooltip: tip(['temp', 'tmin', 'tmax'], lines),
          bands: bands(['temp', 'tmin', 'tmax']),
          ...(coco && iconsReady.value ? { iconRow: weatherIcons(coco) } : {})
        }
      }
    });
  }

  /* Precipitation: values or the running total */
  if (has('prcp')) {
    const prcp = columnValues(list, 'prcp');
    const normal = rowNormals(list, 'prcp', resolution.value, data.value?.meta.normals);
    const hasNormal = normal.some((v) => v !== null);
    const total = prcpMode.value === 'total' && resolution.value !== 'hourly';
    const digits = settings.imperial ? 2 : 1;
    const text = print(units.value.prcp, digits);
    let datasets: any[];
    let lines: Array<[string, Array<number | null>, (v: number) => string]>;
    if (total) {
      // Only comparable if nothing is added without its normal; gaps count for neither
      const comparable = hasNormal && prcp.every((v, i) => v === null || normal[i] !== null);
      const expected = normal.map((v, i) => (prcp[i] === null ? null : v));
      const [sums, normals] = [accumulate(prcp), comparable ? accumulate(expected) : null];
      datasets = [
        line(t('history.accumulated'), sums, COLORS.prcpDark, {
          fill: 'origin',
          backgroundColor: withAlpha(COLORS.prcpDark, 0.14),
          pointBackgroundColor: COLORS.prcpDark
        }),
        ...(normals ? [line(normalLabel, normals, COLORS.normal, NORMAL_LINE)] : [])
      ];
      lines = [[t('history.accumulated'), sums, text], ...(normals ? [[t('normal'), normals, text] as any] : [])];
    } else {
      const withNormal = hasNormal && isLong.value;
      datasets = [
        bar(t('$meteo.prcp'), prcp, COLORS.prcp),
        ...(!withNormal
          ? []
          : resolution.value === 'monthly'
            ? // Only dots with more months
              list.length <= 120
              ? [flatMarkers(normalLabel, normal)]
              : []
            : [line(normalLabel, normal, COLORS.normal, NORMAL_LINE)])
      ];
      lines = [[t('$meteo.prcp'), prcp, text], ...(withNormal ? [[t('normal'), normal, text] as any] : [])];
    }
    result.push({
      id: 'prcp',
      title: t('$meteo.prcp'),
      type: 'bar',
      height: 260,
      data: { labels: times, datasets },
      options: {
        interaction: INTERACTION,
        scales: axes(units.value.prcp, { beginAtZero: true, suggestedMax: settings.imperial ? 0.05 : 1 }),
        plugins: {
          legend: { display: datasets.length > 1, labels: { generateLabels: legendLabels } },
          tooltip: tip(['prcp'], lines),
          bands: bands(['prcp'])
        }
      }
    });
  }

  /** Charts of a single parameter */
  const single = (
    key: Parameter,
    title: string,
    color: string,
    unit: string,
    digits: number,
    type: 'line' | 'bar',
    { scale, convert = (v) => v }: { scale?: Record<string, unknown>; convert?: (v: number) => number } = {}
  ) => {
    if (!has(key)) return;
    const values = columnValues(list, key).map((v) => (v === null ? null : convert(v)));
    result.push({
      id: key,
      title,
      type,
      height: SMALL,
      data: { labels: times, datasets: [type === 'bar' ? bar(title, values, color) : line(title, values, color)] },
      options: {
        interaction: INTERACTION,
        scales: axes(unit, scale),
        plugins: {
          legend: { display: false },
          tooltip: tip([key], [[title, values, print(unit, digits)]]),
          bands: bands([key])
        }
      }
    });
  };

  if (list.some((row) => (row.snwd ?? 0) > 0)) {
    single('snwd', t('$params.snwd'), '#9ecae1', snowUnit.value, snowDigits.value, 'bar', {
      scale: { beginAtZero: true }
    });
  }
  if (resolution.value === 'hourly') {
    single('tsun', t('$meteo.sunshine'), COLORS.tsun, 'min', 0, 'bar', { scale: { min: 0, max: 60 } });
  } else {
    single('tsun', t('$meteo.sunshine'), COLORS.tsun, 'h', resolution.value === 'daily' ? 1 : 0, 'bar', {
      scale: { beginAtZero: true },
      convert: (v) => v / 60
    });
  }

  /* Wind */
  if (has('wspd') || has('wpgt')) {
    const [wspd, wpgt] = [columnValues(list, 'wspd'), columnValues(list, 'wpgt')];
    const wdir = has('wdir') ? columnValues(list, 'wdir') : null;
    const names = t('history.directions').split(',');
    const text = print(units.value.wspd, 0);
    result.push({
      id: 'wind',
      title: t('$meteo.wind'),
      type: 'line',
      height: 260,
      data: {
        labels: times,
        datasets: [
          ...(has('wspd') ? [line(t('$params.wspd'), wspd, COLORS.tmin)] : []),
          ...(has('wpgt') ? [line(t('$params.wpgt'), wpgt, COLORS.tmax, { borderWidth: 1.5 })] : [])
        ]
      },
      options: {
        interaction: INTERACTION,
        scales: {
          ...axes(units.value.wspd, { beginAtZero: true }),
          ...(wdir ? { x: xWithIcons } : {})
        },
        plugins: {
          legend: { labels: { generateLabels: legendLabels } },
          tooltip: tip(
            ['wspd', 'wpgt', 'wdir'],
            [
              [t('$params.wspd'), wspd, text],
              [t('$params.wpgt'), wpgt, text],
              ...(wdir
                ? [
                    [
                      t('$params.wdir'),
                      wdir,
                      (v: number) => `${names[compassIndex(v)]} (${format.number(v, 0)}°)`
                    ] as any
                  ]
                : [])
            ]
          ),
          bands: bands(['wspd', 'wpgt', 'wdir']),
          ...(wdir && has('wspd') ? { iconRow: windArrows(wdir, wspd, COLORS.tmin) } : {})
        }
      }
    });
  }
  single('pres', t('$params.pres'), COLORS.pres, 'hPa', 0, 'line');
  single('rhum', t('$params.rhum'), COLORS.prcpDark, '%', 0, 'line', { scale: { min: 0, max: 100 } });
  single('cldc', t('$params.cldc'), '#b6c1cf', t('history.okta'), 0, 'bar', {
    scale: { min: 0, max: 8, ticks: { stepSize: 2 } }
  });
  return result;
});

/** All charts which this resolution can have, in their order; snow only when there is some */
const groups = computed<ChartConfig[][]>(() => {
  const missing = (id: string, key: Parameter, title: string, type: 'line' | 'bar', height = SMALL) => ({
    id,
    title,
    type,
    height,
    missing: missingText(key)
  });
  const fallbacks: ChartConfig[] = [
    missing('temp', 'temp', t('$meteo.temp'), 'line', 330),
    missing('prcp', 'prcp', t('$meteo.prcp'), 'bar', 260),
    ...(isLong.value ? [] : [missing('wind', 'wspd', t('$meteo.wind'), 'line', 260)]),
    missing('tsun', 'tsun', t('$meteo.sunshine'), 'bar'),
    ...(isLong.value ? [] : [missing('cldc', 'cldc', t('$params.cldc'), 'bar')]),
    missing('pres', 'pres', t('$params.pres'), 'line'),
    ...(isLong.value ? [] : [missing('rhum', 'rhum', t('$params.rhum'), 'line')])
  ];
  const known = new Set(fallbacks.map(({ id }) => id));
  const all = [
    ...fallbacks.map((fallback) => charts.value.find(({ id }) => id === fallback.id) ?? fallback),
    ...charts.value.filter(({ id }) => !known.has(id))
  ];
  // The most important ones take the full width
  const wide = all.filter(({ id }) => ['temp', 'prcp', 'wind'].includes(id));
  const others = all.filter((chart) => !wide.includes(chart));
  const pairs = others.flatMap((_, i) => (i % 2 ? [] : [others.slice(i, i + 2)]));
  return [...wide.map((chart) => [chart]), ...pairs];
});

/** Legend dots in the colour of the line (areas have a pale fill) */
function legendLabels(chart: any) {
  return chart.data.datasets.map((dataset: any, i: number) => {
    const color = dataset.type === 'line' ? dataset.borderColor : dataset.backgroundColor;
    return {
      text: dataset.label,
      fillStyle: color,
      strokeStyle: color,
      pointStyle: 'circle',
      fontColor: '#5d6b7e',
      hidden: !chart.isDatasetVisible(i),
      datasetIndex: i
    };
  });
}

/* Table and export ------------------------------------------------------------------ */

/** Short names: minimum and maximum follow the temperature */
const columns = computed<TableColumn[]>(() => {
  const unitOf = (key: Parameter) => data.value?.meta.units[key];
  const hourly = resolution.value === 'hourly';
  const all: TableColumn[] = [
    { key: 'temp', label: t('$meteo.temp'), unit: unitOf('temp'), digits: 1 },
    { key: 'dwpt', label: t('$params.dwpt'), digits: 1 },
    { key: 'tmin', label: t('history.columns.min'), digits: 1 },
    { key: 'tmax', label: t('history.columns.max'), digits: 1 },
    { key: 'txmn', label: t('history.columns.lowest'), digits: 1 },
    { key: 'txmx', label: t('history.columns.highest'), digits: 1 },
    { key: 'prcp', label: t('$meteo.prcp'), unit: unitOf('prcp'), digits: settings.imperial ? 2 : 1 },
    { key: 'snwd', label: t('$meteo.snow'), unit: snowUnit.value, digits: snowDigits.value },
    // With an arrow for the direction
    { key: 'wspd', label: t('$meteo.wind'), unit: units.value.wspd, digits: 1 },
    { key: 'wpgt', label: t('$meteo.gust'), unit: has('wspd') ? undefined : units.value.wspd, digits: 1 },
    { key: 'rhum', label: t('$meteo.humidity'), unit: unitOf('rhum'), digits: 0 },
    { key: 'pres', label: t('$meteo.pres'), unit: unitOf('pres'), digits: 1 },
    { key: 'cldc', label: t('history.columns.clouds'), unit: t('history.okta'), digits: 0 },
    // Minutes of an hour, hours of a day or more
    hourly
      ? { key: 'tsun', label: t('$meteo.sunshine'), unit: 'min', digits: 0 }
      : { key: 'tsun', label: t('$meteo.sunshine'), unit: 'h', digits: isLong.value ? 0 : 1, factor: 1 / 60 }
  ];
  const shown = all.filter(({ key }) => has(key));
  // Without the average, the first extreme shows the unit
  if (shown[0] && !shown[0].unit) shown[0].unit = unitOf('temp') ?? units.value.temp;
  return shown;
});

/** The weather is the last column of files */
const exported = computed(() => [...present.value].sort((a, b) => Number(a === 'coco') - Number(b === 'coco')));
</script>

<style lang="scss" scoped>
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

.history-toolbar {
  position: relative;
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 0.75rem;
  align-items: center;
  margin-bottom: 1rem;
}

// As high as the period next to it
.history-toolbar .pills {
  height: 38px;
}

.history-resolution {
  @include media-breakpoint-down(lg) {
    display: none;
  }
}

// Everything in one line on small screens
.history-select {
  display: none;

  @include media-breakpoint-down(lg) {
    display: block;
    flex-shrink: 0;
    width: auto;
    height: 38px;
    padding: 0 1.9rem 0 0.7rem;
    border-radius: 9px;
    background-position: right 0.6rem center;
    font-size: 0.8125rem;
    font-weight: 500;
  }
}

.history-view {
  display: none;
  width: 38px;
  height: 38px;
  padding: 0;
  border: 1px solid var(--ms-border-strong);
  border-radius: 9px;
  background: #fff;
  color: var(--ms-muted);
  font-size: 0.85rem;
}

@include media-breakpoint-down(md) {
  .history-toolbar {
    flex-wrap: nowrap;
    gap: 0.5rem;
  }

  .history-views,
  .history-export {
    display: none;
  }

  .history-view {
    display: block;
  }
}

.history-kpis {
  margin-top: 2.5rem;

  @include media-breakpoint-down(sm) {
    margin-top: 1.5rem;
  }
}

.history-origin {
  margin: 1.5rem 0 0;
  color: var(--ms-muted);
  font-size: 0.8rem;
  line-height: 1.5;

  > span:not(:last-child) {
    margin-right: 0.3rem;
  }

  i {
    display: inline-block;
    width: 22px;
    height: 12px;
    margin-right: 0.45rem;
    border: 1px solid rgba(124, 77, 204, 0.25);
    border-radius: 3px;
    vertical-align: -1px;
  }
}

.history-actions {
  display: flex;
  gap: 0.5rem;
  align-items: center;
  margin-left: auto;
}

:deep(.history-empty-actions) {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  justify-content: center;
  margin-top: 1rem;
}
</style>

<i18n src="./location.i18n.json" />

<i18n src="../../i18n/conditions.json" />
