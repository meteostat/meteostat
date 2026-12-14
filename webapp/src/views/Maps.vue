<template>
  <div class="maps-page">
    <h1 class="visually-hidden">
      {{ t('title') }}
    </h1>

    <div
      ref="stage"
      class="maps-stage"
      :style="{ '--list-inset': `${listInset}px` }"
    >
      <StationMap
        ref="map"
        :points="points"
        :parameter="parameter"
        :units="units"
        :locale="locale"
        :decimals="decimals"
        :view="view"
        :marker="marker"
        :cluster-radius="clusterRadius"
        :selected="selected?.id ?? null"
        :inset-right="listInset"
        :highlighted="hovered"
        :overlays="shownOverlays"
        :time="overlayTime"
        :cluster-title="
          (count: number, aggregate: string) =>
            t(aggregate === 'mostCommon' ? 'clusterTitleCommon' : 'clusterTitle', { count }, count)
        "
        :condition-name="(code: number) => t(`conditions.${code}`)"
        :group-name="(id: string) => t(`conditionGroups.${id}`)"
        @select="selected = $event"
        @move="setView"
        @bounds="bounds = $event"
        @overlay-time="(id: OverlayId, image: number | null) => (overlayTimes[id] = image)"
      />

      <!-- Display options (layers, station density), location, download, fullscreen and info, under the zoom control -->
      <div class="maps-tools">
        <MapOptions
          :density="density"
          :levels="densityLevels"
          :decimals="decimals"
          :labels="optionLabels"
          :layers="layerOptions"
          :active="overlays"
          @update:density="settings.mapDensity = $event"
          @update:decimals="settings.mapDecimals = $event"
          @update:active="setOverlays"
        />
        <MapLocate
          :labels="locateLabels"
          @locate="showLocation"
        />
        <button
          ref="listButton"
          type="button"
          class="maps-list-button"
          :class="{ open: listOpen }"
          :title="t('list.open')"
          :aria-label="t('list.open')"
          :aria-expanded="listOpen"
          :aria-controls="listOpen ? 'maps-station-list' : undefined"
          @click="toggleList(true)"
        >
          <icon :icon="['fas', 'list']" />
        </button>
        <MapDownload
          :labels="downloadLabels"
          :capture="snapshot"
          :filename="downloadName"
        />
        <MapFullscreen
          :labels="fullscreenLabels"
          :target="() => $refs.stage as HTMLElement"
          @change="onFullscreen"
        />
        <MapInfo
          :labels="infoLabels"
          :intro="t('info.intro')"
          :sections="infoSections"
        />
      </div>

      <!-- Stations in view -->
      <MapStationList
        v-if="listOpen"
        id="maps-station-list"
        ref="list"
        :inline="fullscreen"
        :points="listPoints"
        :parameter="parameter"
        :units="units"
        :locale="locale"
        :decimals="decimals"
        :selected="selected?.id ?? null"
        :labels="listLabels"
        :autofocus="listFocus"
        :condition-name="(code: number) => t(`conditions.${code}`)"
        @select="selectFromList"
        @hover="hovered = $event?.id ?? null"
        @close="closeList(true)"
      />

      <!-- Selected station -->
      <section
        v-if="selected"
        class="maps-station"
        :aria-label="selected.name"
      >
        <header class="maps-station-head">
          <img
            :src="flagUrl(selected.country)"
            class="maps-station-flag"
            alt=""
            width="20"
            height="15"
          >
          <div class="maps-station-name">
            <h2>{{ selected.name }}</h2>
            <span>
              <code>{{ selected.id }}</code>
              <template v-if="selected.elevation !== null"> · {{ selected.elevation }} m</template>
            </span>
          </div>
          <button
            type="button"
            class="btn-close"
            :aria-label="t('close')"
            @click="selected = null"
          />
        </header>
        <dl
          v-if="stationValues.length"
          class="maps-station-values"
        >
          <div
            v-for="item in stationValues"
            :key="item.id"
            class="maps-station-value"
            :class="{ active: item.id === parameter.id }"
            :title="t(`params.${item.id}`)"
          >
            <dt :class="{ active: item.id === parameter.id }">
              <icon
                :icon="['fas', item.icon]"
                class="maps-station-icon"
              />
              <span class="maps-station-label">{{ t(`params.${item.id}`) }}</span>
            </dt>
            <dd :class="{ active: item.id === parameter.id }">
              {{ item.value }}
              <small>{{ item.unit }}</small>
            </dd>
          </div>
        </dl>
        <p
          v-else
          class="maps-station-empty"
        >
          {{ t('noData') }}
        </p>
        <footer class="maps-station-foot">
          <span v-if="selectedTime && loaded?.mode === 'observations'">
            {{ t('observed', { time: formatTime(selectedTime) }) }}
          </span>
          <router-link
            :to="$lp(`/station/${selected.id}`)"
            class="maps-station-link"
          >
            {{ t('viewStation') }}
            <icon :icon="['fas', 'arrow-right']" />
          </router-link>
          <!-- Own line: a long list of sources takes the panel's full width -->
          <span
            v-if="selectedTime && loaded?.mode === 'observations' && stationSources.length"
            class="maps-station-source"
          >
            {{ t('source', { sources: stationSources.join(', ') }, stationSources.length) }}
          </span>
        </footer>
      </section>

      <!-- Parameter, timeline and legend -->
      <div class="maps-controls">
        <div
          class="maps-controls-pickers"
          :class="{ 'has-date': hasDate }"
        >
          <MapPicker
            :model-value="mode"
            :options="modeOptions"
            :label="t('dataset')"
            icon-only
            @update:model-value="setMode"
          />
          <MapPicker
            :model-value="parameter.id"
            :options="parameterOptions"
            :label="t('parameter')"
            icon-only
            @update:model-value="setParameter"
          />
          <MapDate
            v-if="hasDate"
            :model-value="date"
            :min="minDate"
            :max="maxDate"
            :locale="locale"
            :labels="dateLabels"
            :unit="mode === 'monthly' ? 'month' : 'day'"
            @update:model-value="setDate"
          />
        </div>
        <MapTimeline
          v-if="steps.length"
          v-model="step"
          class="maps-controls-timeline"
          :steps="steps"
          :live="loaded?.mode === 'observations'"
          :unit="timelineUnit"
          :locale="locale"
          :labels="timelineLabels"
          :has-previous="hasPrevious"
          :has-next="hasNext"
          :loading="loading"
          :info="t('stationCount', { count: points.length.toLocaleString(locale) }, points.length)"
          @previous-range="previousRange"
          @next-range="nextRange"
          @playing="playing = $event"
        >
          <!-- Phones: the time opens the calendar (instead of the date picker next to the pickers) -->
          <template
            v-if="hasDate"
            #time="{ time }"
          >
            <MapDate
              compact
              :label="time"
              :model-value="date"
              :min="minDate"
              :max="maxDate"
              :locale="locale"
              :labels="dateLabels"
              :unit="mode === 'monthly' ? 'month' : 'day'"
              @update:model-value="setDate"
            />
          </template>
          <MapLegend
            :parameter="parameter"
            :units="units"
            :locale="locale"
            :note="legendNote"
            :group-label="(id: string) => t(`conditionGroups.${id}`)"
          />
        </MapTimeline>
      </div>

      <!-- Loading / error / empty -->
      <div
        v-if="loading || (!data && !error)"
        class="maps-overlay"
        role="status"
      >
        <span
          class="spinner-border spinner-border-sm text-primary me-2"
          aria-hidden="true"
        />
        {{ t(loadingKeys[mode]) }}
      </div>
      <div
        v-else-if="error && !data"
        class="maps-overlay maps-overlay-error"
      >
        <LoadError @retry="load()" />
      </div>
      <div
        v-else-if="data && points.length === 0"
        class="maps-overlay"
      >
        {{ t(noDataKeys[loaded?.mode ?? mode]) }}
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed, markRaw } from 'vue';
import { useI18n } from 'vue-i18n';
import { useHead } from '@unhead/vue';
import { useSettingsStore } from '~/stores/settings';
import { mapsTitle, mapsDescription, localizedUrl } from '~/seo/meta';
import { flagUrl } from '~/utils/flags';
import LoadError from '~/components/alerts/LoadError.vue';
import StationMap from '~/components/maps/StationMap.vue';
import MapLegend from '~/components/maps/MapLegend.vue';
import MapTimeline, { type TimelineLabels, type TimelineUnit } from '~/components/maps/MapTimeline.vue';
import MapPicker, { type MapPickerOption } from '~/components/maps/MapPicker.vue';
import MapOptions, { type MapLayerOption, type MapOptionsLabels } from '~/components/maps/MapOptions.vue';
import MapLocate, { type MapLocateLabels } from '~/components/maps/MapLocate.vue';
import MapDownload, { type MapDownloadLabels } from '~/components/maps/MapDownload.vue';
import MapFullscreen, { type MapFullscreenLabels } from '~/components/maps/MapFullscreen.vue';
import MapDate, { type MapDateLabels } from '~/components/maps/MapDate.vue';
import MapInfo, { type MapInfoLabels, type MapInfoSection } from '~/components/maps/MapInfo.vue';
import MapStationList, { type MapStationListLabels } from '~/components/maps/MapStationList.vue';
import { pointsInBounds, type MapBounds } from '~/components/maps/stationList';
import type { BulkLoader } from '~/components/maps/loadBulk';
import type { MapCaption } from '~/components/maps/caption';
import { CONDITION_GROUPS } from '~/utils/conditions';
import {
  dayRange,
  firstDate,
  formatHour,
  hourlySelection,
  hourlySteps,
  lastDate,
  shiftDate
} from '~/components/maps/hourly';
import {
  DAY,
  dailyDate,
  dailySteps,
  firstDailyDate,
  formatUtcDate,
  lastDailyDate,
  monthRange,
  utcDate
} from '~/components/maps/daily';
import {
  firstMonthlyDate,
  formatMonth,
  lastMonthlyDate,
  monthlyDate,
  monthlySteps,
  yearRange
} from '~/components/maps/monthly';
import {
  formatNormalsMonth,
  isAnnual,
  normalsIndex,
  normalsMonth,
  normalsRange,
  normalsSteps,
  periodLabel,
  referencePeriod
} from '~/components/maps/normals';
import providers from '~/data/providers.json';
import {
  valueAt,
  sourceAt,
  MAX_AGE,
  timelineSteps,
  type MapPoint,
  type MapStation,
  type ObservationData
} from '~/components/maps/observations';
import {
  MAP_MODES,
  DEFAULT_PARAMETER,
  MAP_DENSITIES,
  DEFAULT_DENSITY,
  clusterRadius,
  parametersFor,
  findParameter,
  formatValue,
  legendTicks,
  type MapMode,
  type MapParameter,
  type ScaleKey,
  type UnitSystem
} from '~/components/maps/parameters';
import { MAP_OVERLAYS, OVERLAY_IDS, overlaysQuery, parseOverlays, type OverlayId } from '~/components/maps/overlays';
import {
  locationQuery,
  parseMarker,
  parseView,
  sameView,
  viewQuery,
  type MapMarker,
  type MapView
} from '~/components/maps/view';

/** observations.parquet is regenerated every few minutes */
const REFRESH_INTERVAL = 10 * 60 * 1000;

/**
 * The selected hour goes to the URL after this time without changes: follows playback (a step
 * every 700 ms), but not every position while dragging the slider
 */
const TIME_DELAY = 250;

/**
 * While playing, the overlays (satellite images) only follow the timeline once it rests on a step
 * this long: their images load slower than the steps change
 */
const OVERLAY_DELAY = 2000;

const LOADING_KEYS: Record<MapMode, string> = {
  observations: 'loadingData',
  hourly: 'loadingHourly',
  daily: 'loadingDaily',
  monthly: 'loadingMonthly',
  normals: 'loadingNormals'
};

const NO_DATA_KEYS: Record<MapMode, string> = {
  observations: 'noData',
  hourly: 'noHourlyData',
  daily: 'noDailyData',
  monthly: 'noMonthlyData',
  normals: 'noNormalsData'
};

/** Sections of the info panel and their icons */
const INFO_ICONS: Record<string, string> = {
  datasets: 'clock',
  parameters: 'temperature-half',
  timeline: 'play',
  stations: 'map-marker-alt',
  layers: 'cloud-bolt',
  download: 'download'
};

export default defineComponent({
  name: 'WeatherMaps',

  components: {
    StationMap,
    MapLegend,
    MapTimeline,
    MapPicker,
    MapOptions,
    MapLocate,
    MapFullscreen,
    MapDownload,
    MapDate,
    MapInfo,
    MapStationList,
    LoadError
  },

  setup() {
    const { t, locale } = useI18n();
    const settings = useSettingsStore();

    useHead({
      title: computed(() => mapsTitle(locale.value)),
      meta: computed(() => [{ name: 'description', content: mapsDescription(locale.value) }]),
      link: computed(() => [{ rel: 'canonical', href: localizedUrl(locale.value, '/maps') }])
    });

    return { t, locale, settings, flagUrl, loadingKeys: LOADING_KEYS, noDataKeys: NO_DATA_KEYS };
  },

  data() {
    return {
      data: null as ObservationData | null,
      /**
       * What `data` contains: the mode and, for hourly, daily and monthly data, the day, month or
       * year [from, to) (normals: the reference period's first year, which their steps are in)
       */
      loaded: null as { mode: MapMode; from: number; to: number } | null,
      /** A (non-background) load is in progress */
      loading: false,
      /** Number of the latest load: older ones that finish later are ignored */
      request: 0,
      bulkLoader: null as BulkLoader | null,
      error: false,
      selected: null as MapStation | null,
      /** Time of the image each enabled overlay shows (null: none for the selected time) */
      overlayTimes: {} as Partial<Record<OverlayId, number | null>>,
      /** The timeline is playing */
      playing: false,
      /** Time the overlays show: the selected time, but not every step while playing */
      overlayTime: null as number | null,
      /** Moves overlayTime to a step that playback rests on (OVERLAY_DELAY) */
      overlayTimer: undefined as ReturnType<typeof setTimeout> | undefined,
      /** Index of the selected timeline step (the last one: latest observations) */
      step: 0,
      refreshTimer: undefined as ReturnType<typeof setInterval> | undefined,
      /**
       * Step to select once the day or month being loaded is there: its first or last one (the
       * timeline went on from the end or start of the previous one)
       */
      edge: null as 'first' | 'last' | null,
      /** Writes the selected hour or date to the URL once the timeline rests for a moment */
      timeTimer: undefined as ReturnType<typeof setTimeout> | undefined,
      /** The list of stations in view is open */
      listOpen: false,
      /** Visible area of the map, without the part the station list covers */
      bounds: null as MapBounds | null,
      /** Move the focus to the station list when it opens (not when it opens with the page) */
      listFocus: true,
      /** Width of the map the station list covers (px): 0 while closed */
      listInset: 0,
      /** Station hovered in the list: highlighted on the map */
      hovered: null as string | null,
      /** The map is fullscreen */
      fullscreen: false,
      /**
       * Monthly data: load the anomalies too (needs the normals). Set once an anomaly parameter
       * is selected, so switching parameters afterwards doesn't reload the data.
       */
      anomalies: false
    };
  },

  computed: {
    mode(): MapMode {
      const mode = MAP_MODES.find((item) => item.id === this.$route.query.mode && item.available);
      return mode?.id ?? 'observations';
    },

    parameters(): MapParameter[] {
      return parametersFor(this.mode, this.scale);
    },

    /** Scales of the parameters: the mode's, or those of the annual normals (totals of a year) */
    scale(): ScaleKey {
      const annual = this.mode === 'normals' && this.time !== null && isAnnual(this.time, referencePeriod());
      return annual ? 'annual' : this.mode;
    },

    modeOptions(): MapPickerOption[] {
      return MAP_MODES.map((item) => ({
        id: item.id,
        icon: item.icon,
        label: this.t(`modes.${item.id}`),
        disabled: !item.available,
        badge: !item.available ? this.t('soon') : item.beta ? this.t('beta') : undefined,
        title: !item.available
          ? this.t('comingSoon')
          : item.beta
            ? this.t(`betaNotes.${item.id}`, { period: this.referencePeriod })
            : undefined
      }));
    },

    parameterOptions(): MapPickerOption[] {
      return this.parameters.map((item) => ({
        id: item.id,
        icon: item.icon,
        label: this.t(`params.${item.id}`),
        title: item.anomaly ? this.t('anomalyNote', { period: this.referencePeriod }) : undefined
      }));
    },

    parameter(): MapParameter {
      const parameter = findParameter(this.$route.query.parameter, this.scale);
      return parameter && parameter.modes.includes(this.mode)
        ? parameter
        : findParameter(DEFAULT_PARAMETER, this.scale)!;
    },

    /**
     * Selected day and time step from the URL.
     * Hourly data: ?time=YYYY-MM-DDTHHZ (UTC: the same moment in every time zone; the day is its
     * local day), else ?date=YYYY-MM-DD, else yesterday. Daily data: ?date=YYYY-MM-DD, else yesterday.
     * Monthly data: ?date=YYYY-MM, else the previous month (date: its first day, YYYY-MM-01).
     * Normals: ?month=1–12 or ?month=year, else the current month (date: its step's date).
     * time: the step to select (an hour or a date's UTC midnight), null if the URL doesn't name one
     */
    selection(): { date: string; time: number | null } {
      if (this.mode === 'normals') {
        const time = normalsSteps(referencePeriod())[normalsMonth(this.$route.query.month)];
        return { date: formatUtcDate(time), time };
      }
      if (this.mode === 'daily') {
        const date = dailyDate(this.$route.query.date);
        return { date, time: utcDate(date) };
      }
      if (this.mode === 'monthly') {
        const date = monthlyDate(this.$route.query.date);
        return { date, time: utcDate(date) };
      }
      return hourlySelection(this.$route.query);
    },

    date(): string {
      return this.selection.date;
    },

    /** Hour, date or month from the URL (hourly, daily and monthly data, normals) */
    urlTime(): number | null {
      return this.mode === 'observations' ? null : this.selection.time;
    },

    minDate(): string {
      if (this.mode === 'monthly') return firstMonthlyDate();
      return this.mode === 'daily' ? firstDailyDate() : firstDate();
    },

    maxDate(): string {
      if (this.mode === 'monthly') return lastMonthlyDate();
      return this.mode === 'daily' ? lastDailyDate() : lastDate();
    },

    /** Time range to load: the local day (hourly data), the month (daily data) or the year (monthly data) */
    range(): [number, number] {
      if (this.mode === 'hourly') return dayRange(this.date);
      if (this.mode === 'daily') return monthRange(this.date);
      if (this.mode === 'monthly') return yearRange(this.date);
      if (this.mode === 'normals') return normalsRange(referencePeriod());
      return [0, 0];
    },

    /**
     * What to load: changes reload the data (daily data: another date of the month doesn't;
     * monthly data: another month of the year doesn't)
     */
    source(): string {
      if (this.mode === 'monthly' && this.anomalies) return `${this.mode}:${this.range[0]}:anomalies`;
      return this.mode === 'observations' || this.mode === 'normals' ? this.mode : `${this.mode}:${this.range[0]}`;
    },

    /** The date or month can be picked (not for the latest observations and the normals, whose timeline shows all) */
    hasDate(): boolean {
      return this.mode !== 'observations' && this.mode !== 'normals';
    },

    /** Reference period of the anomalies, e.g. "1991–2020" */
    referencePeriod(): string {
      return periodLabel(referencePeriod());
    },

    /** Explanation of the color scale (anomalies: their reference period) */
    legendNote(): string {
      const note = this.t('legendNote');
      return this.parameter.anomaly ? `${this.t('anomalyNote', { period: this.referencePeriod })}. ${note}` : note;
    },

    /** The day (hourly data), month (daily data) or year (monthly data) before the loaded one is available */
    hasPrevious(): boolean {
      if (this.mode === 'hourly') return this.date > this.minDate;
      if (this.mode === 'daily' || this.mode === 'monthly') return formatUtcDate(this.range[0]) > this.minDate;
      return false;
    },

    /** The day, month or year after the loaded one is available */
    hasNext(): boolean {
      if (this.mode === 'hourly') return this.date < this.maxDate;
      if (this.mode === 'daily' || this.mode === 'monthly') return formatUtcDate(this.range[1]) <= this.maxDate;
      return false;
    },

    dateLabels(): MapDateLabels {
      if (this.mode === 'monthly') {
        return {
          date: this.t('month'),
          previous: this.t('previousMonth'),
          next: this.t('nextMonth'),
          previousYear: this.t('previousYear'),
          nextYear: this.t('nextYear')
        };
      }
      return { date: this.t('date'), previous: this.t('previousDay'), next: this.t('nextDay') };
    },

    /** Steps of the loaded data: hours, dates, months or calendar months */
    timelineUnit(): TimelineUnit {
      if (this.loaded?.mode === 'daily') return 'day';
      if (this.loaded?.mode === 'normals') return 'calendarMonth';
      return this.loaded?.mode === 'monthly' ? 'month' : 'hour';
    },

    /** Observations are shown for a while; hourly, daily and monthly data only at their hour, date or month */
    maxAge(): number {
      return this.loaded?.mode === 'observations' ? MAX_AGE : 0;
    },

    /** Map center and zoom (URL: ?lat=…&lon=…&zoom=…) */
    view(): MapView {
      return parseView(this.$route.query);
    },

    /** Highlighted location (URL: ?marker=lat,lon), e.g. from a station or place page */
    marker(): MapMarker | null {
      return parseMarker(this.$route.query);
    },

    /** Station density level (user setting) and its cluster radius */
    density(): number {
      const level = this.settings.mapDensity;
      return Number.isInteger(level) && level >= 0 && level < MAP_DENSITIES.length ? level : DEFAULT_DENSITY;
    },

    /** Weather overlays (URL: ?layers=clouds,radar) */
    overlays(): OverlayId[] {
      return parseOverlays(this.$route.query);
    },

    /**
     * Overlays on the map: only on the live and hourly maps (an image shows a moment, not a
     * whole day or month). The URL keeps them for the other modes.
     */
    shownOverlays(): OverlayId[] {
      return this.overlayModes ? this.overlays : [];
    },

    /** The mode shows moments, which weather images can be shown for */
    overlayModes(): boolean {
      return this.mode === 'observations' || this.mode === 'hourly';
    },

    layerOptions(): MapLayerOption[] {
      if (!this.overlayModes) return [];
      return MAP_OVERLAYS.map(({ id, source }) => {
        let note = this.t(`layers.${id}Info`);
        if (this.overlays.includes(id) && id in this.overlayTimes) {
          const image = this.overlayTimes[id];
          note =
            image === null || image === undefined
              ? this.t('layers.unavailable')
              : this.t(source.kind === 'strikes' ? 'layers.strikes' : 'layers.image', { time: this.formatTime(image) });
        }
        return { id, label: this.t(`layers.${id}`), note };
      });
    },

    densityLevels(): number {
      return MAP_DENSITIES.length;
    },

    /** Values on the map with decimals (user setting) */
    decimals(): boolean {
      return this.settings.mapDecimals === true;
    },

    clusterRadius(): number {
      return clusterRadius(this.density);
    },

    optionLabels(): MapOptionsLabels {
      return {
        options: this.t('options.title'),
        layers: this.t('options.layers'),
        density: this.t('options.density'),
        fewer: this.t('options.fewer'),
        more: this.t('options.more'),
        decimals: this.t('options.decimals')
      };
    },

    locateLabels(): MapLocateLabels {
      return { locate: this.t('locate.title'), failed: this.t('locate.failed') };
    },

    downloadLabels(): MapDownloadLabels {
      return { download: this.t('download.title'), failed: this.t('download.failed') };
    },

    /**
     * File name of a map image: parameter and time (UTC), e.g. meteostat-temp-2026-12-09-1400
     * (monthly data: the month, e.g. meteostat-temp-2026-11; normals: period and calendar month,
     * e.g. meteostat-temp-normals-1991-2020-11)
     */
    downloadName(): string {
      // 2026-12-09T14:00 → 2026-12-09-1400
      let stamp =
        this.time === null ? null : new Date(this.time).toISOString().slice(0, 16).replace('T', '-').replace(':', '');
      if (this.time !== null && this.loaded?.mode === 'monthly') stamp = formatMonth(this.time);
      if (this.time !== null && this.loaded?.mode === 'normals') {
        const period = referencePeriod();
        const month = isAnnual(this.time, period) ? 'year' : formatMonth(this.time).slice(5);
        stamp = `normals-${period.start}-${period.end}-${month}`;
      }
      return ['meteostat', this.parameter.id, stamp].filter(Boolean).join('-');
    },

    /** Below downloaded map images: parameter and unit, dataset and time, color scale */
    caption(): MapCaption {
      const { parameter, time, locale } = this;
      const mode = this.loaded?.mode ?? this.mode;
      const unit = parameter.unit[this.units];
      let when = '';
      if (time !== null && mode === 'normals') {
        // A calendar month (or the year) of the reference period
        const month = isAnnual(time, referencePeriod())
          ? this.t('annual')
          : new Date(time).toLocaleDateString(locale, { month: 'long', timeZone: 'UTC' });
        when = `${month} ${this.referencePeriod}`;
      } else if (time !== null && mode === 'monthly') {
        // Months are UTC months
        when = new Date(time).toLocaleDateString(locale, { month: 'long', year: 'numeric', timeZone: 'UTC' });
      } else if (time !== null) {
        when =
          mode === 'daily'
            ? // Dates are UTC days
              new Date(time).toLocaleDateString(locale, {
                weekday: 'long',
                day: 'numeric',
                month: 'long',
                year: 'numeric',
                timeZone: 'UTC'
              })
            : // Local time, with its zone: the image may be viewed elsewhere
              new Date(time).toLocaleString(locale, {
                weekday: 'short',
                day: 'numeric',
                month: 'short',
                year: 'numeric',
                hour: '2-digit',
                minute: '2-digit',
                timeZoneName: 'short'
              });
      }
      return {
        title: unit ? `${this.t(`params.${parameter.id}`)} (${unit})` : this.t(`params.${parameter.id}`),
        subtitle: [
          this.t(`modes.${mode}`),
          when,
          parameter.anomaly ? this.t('anomalyNote', { period: this.referencePeriod }) : ''
        ]
          .filter(Boolean)
          .join(' · '),
        legend: parameter.categorical
          ? {
              groups: CONDITION_GROUPS.map((group) => ({
                color: group.color,
                label: this.t(`conditionGroups.${group.id}`)
              }))
            }
          : { colors: parameter.colors, ticks: legendTicks(parameter, this.units, locale) }
      };
    },

    infoLabels(): MapInfoLabels {
      return { title: this.t('info.title'), close: this.t('close') };
    },

    /** What the maps can do */
    infoSections(): MapInfoSection[] {
      return Object.entries(INFO_ICONS).map(([id, icon]) => ({
        icon,
        heading: this.t(`info.sections.${id}.heading`),
        text: this.t(`info.sections.${id}.text`, { period: this.referencePeriod })
      }));
    },

    fullscreenLabels(): MapFullscreenLabels {
      return { enter: this.t('fullscreen.enter'), exit: this.t('fullscreen.exit') };
    },

    units(): UnitSystem {
      return this.settings.imperial ? 'imperial' : 'metric';
    },

    steps(): number[] {
      const { data, loaded } = this;
      if (!data || !loaded) return [];
      if (loaded.mode === 'hourly') return hourlySteps(loaded.from, loaded.to, data.updated);
      if (loaded.mode === 'daily') return dailySteps(loaded.from, loaded.to, data.updated);
      if (loaded.mode === 'monthly') return monthlySteps(loaded.from, loaded.to, data.updated);
      if (loaded.mode === 'normals') return normalsSteps(referencePeriod());
      return timelineSteps(data);
    },

    /** Selected time (ms since epoch) */
    time(): number | null {
      return this.steps[this.step] ?? null;
    },

    /** Stations with a value of the current parameter at the selected time */
    points(): MapPoint[] {
      const { data, time, parameter } = this;
      if (!data || time === null) return [];
      const series = data.series[parameter.id];
      const points: MapPoint[] = [];
      for (const station of data.stations) {
        const observed = valueAt(data, series, station.index, time, this.maxAge);
        if (!observed) continue;
        points.push({
          station,
          value: observed[0],
          time: observed[1],
          // Not in the daily and monthly data
          wdir: parameter.direction ? valueAt(data, data.series.wdir, station.index, time, this.maxAge)?.[0] : undefined
        });
      }
      // Thousands of objects: don't make them reactive
      return markRaw(points);
    },

    /** Stations in view (only while the list is open) */
    listPoints(): MapPoint[] {
      if (!this.listOpen || !this.bounds) return [];
      return markRaw(pointsInBounds(this.points, this.bounds));
    },

    listLabels(): MapStationListLabels {
      const unit = this.parameter.unit[this.units];
      const name = this.t(`params.${this.parameter.id}`);
      return {
        title: this.t('list.title'),
        close: this.t('close'),
        count: (count: number) => this.t('stationCount', { count: count.toLocaleString(this.locale) }, count),
        station: this.t('list.station'),
        elevation: this.t('list.elevation'),
        elevationTitle: `${this.t('list.elevation')} (m)`,
        value: unit || name,
        valueTitle: unit ? `${name} (${unit})` : name,
        more: this.t('list.more'),
        empty: this.t('list.empty'),
        search: this.t('list.search'),
        noMatch: this.t('list.noMatch')
      };
    },

    /** Values of the selected station at the selected time, current parameter first */
    stationValues(): Array<{ id: string; icon: string; value: string; unit: string; source?: string }> {
      const { data, time, selected } = this;
      if (!data || time === null || !selected) return [];
      return [...this.parameters]
        .sort((a, b) => Number(b.id === this.parameter.id) - Number(a.id === this.parameter.id))
        .flatMap((item) => {
          const observed = valueAt(data, data.series[item.id], selected.index, time, this.maxAge);
          return observed
            ? [
                {
                  id: item.id,
                  icon: item.icon,
                  // Weather condition: its name
                  value: item.categorical
                    ? this.t(`conditions.${Math.round(observed[0])}`)
                    : formatValue(item, observed[0], this.units, this.locale, item.detailDigits?.[this.units]),
                  unit: item.unit[this.units],
                  source: sourceAt(data, data.series[item.id], selected.index, time, this.maxAge)
                }
              ]
            : [];
        });
    },

    /** Names of the sources of the selected station's values, the current parameter's first */
    stationSources(): string[] {
      const ids = this.stationValues.flatMap((item) => (item.source ? [item.source] : []));
      return [...new Set(ids)].map((id) => providers.find((provider) => provider.id === id)?.name ?? id);
    },

    selectedTime(): number | null {
      const { data, time, selected } = this;
      if (!data || time === null || !selected) return null;
      return valueAt(data, data.series[this.parameter.id], selected.index, time, this.maxAge)?.[1] ?? null;
    },

    timelineLabels(): TimelineLabels {
      const keys = ['time', 'first', 'previous', 'next', 'play', 'pause', 'latest', 'now', 'localTime'] as const;
      const labels = Object.fromEntries(
        keys.map((key) => [key, this.t(`timeline.${key}`)])
      ) as unknown as TimelineLabels;
      if (this.loaded?.mode === 'daily') {
        labels.time = this.t('date');
        labels.previous = this.t('previousDay');
        labels.next = this.t('nextDay');
      } else if (this.loaded?.mode === 'monthly' || this.loaded?.mode === 'normals') {
        labels.time = this.t('month');
        labels.year = this.t('annual');
        labels.previous = this.t('previousMonth');
        labels.next = this.t('nextMonth');
      }
      return labels;
    }
  },

  watch: {
    /**
     * An anomaly parameter: load the anomalies from now on. Immediate and before `source`, so the
     * first load already includes them.
     */
    parameter: {
      handler(parameter: MapParameter) {
        if (parameter.anomaly) this.anomalies = true;
      },
      immediate: true
    },

    source() {
      this.load();
    },

    step() {
      if (this.loaded?.mode === 'observations') return;
      clearTimeout(this.timeTimer);
      this.timeTimer = setTimeout(() => this.writeTime(), TIME_DELAY);
    },

    /** Update overlayTime; while playing, delay updates so overlays only change after OVERLAY_DELAY */
    time: {
      handler(time: number | null) {
        clearTimeout(this.overlayTimer);
        if (!this.playing) this.overlayTime = time;
        else this.overlayTimer = setTimeout(() => (this.overlayTime = this.time), OVERLAY_DELAY);
      },
      immediate: true
    },

    /** Stopped: the overlays catch up with the selected time */
    playing(playing: boolean) {
      if (playing) return;
      clearTimeout(this.overlayTimer);
      this.overlayTime = this.time;
    },

    shownOverlays(ids: OverlayId[]) {
      for (const id of OVERLAY_IDS) if (!ids.includes(id)) delete this.overlayTimes[id];
    },

    /**
     * Other hour of the same day, date of the same month or month of the same year in the URL
     * (e.g. the date picker or back/forward in the browser)
     */
    urlTime(time: number | null) {
      if (time === null || this.loaded?.mode !== this.mode || this.loaded.mode === 'observations') return;
      const index = this.steps.indexOf(time);
      if (index >= 0) this.step = index;
      // Daily / monthly data: a date or month of the loaded range without data yet → the latest one (also in the URL)
      else if (this.loaded.mode !== 'hourly' && this.loaded.from === this.range[0] && this.steps.length) {
        this.step = this.steps.length - 1;
        this.writeTime();
      }
    }
  },

  mounted() {
    this.load();
    // Desktop: the list of stations in view is open from the start (phones: it covers the map)
    if (window.matchMedia('(min-width: 992px)').matches) this.toggleList(false);
    this.refreshTimer = setInterval(() => {
      // Only the observations change every few minutes
      if (document.visibilityState === 'visible' && this.mode === 'observations') this.load(true);
    }, REFRESH_INTERVAL);
  },

  beforeUnmount() {
    window.removeEventListener('resize', this.measureList);
    clearInterval(this.refreshTimer);
    clearTimeout(this.timeTimer);
    clearTimeout(this.overlayTimer);
    this.bulkLoader?.dispose();
  },

  methods: {
    /** Image of the map (without the controls and panels around it), with a caption below */
    snapshot(): Promise<Blob> {
      const map = this.$refs.map as InstanceType<typeof StationMap> | undefined;
      return map ? map.snapshot(this.caption) : Promise.reject(new Error('The map is not ready'));
    },

    /** Leaflet only tracks window resizes: let it know the stage changed its size */
    onFullscreen(active: boolean) {
      this.fullscreen = active;
      this.$nextTick(() => {
        (this.$refs.map as InstanceType<typeof StationMap> | undefined)?.invalidateSize();
        this.measureList();
      });
    },

    /** @param focus Move the focus to the list when it opens */
    toggleList(focus = true) {
      if (this.listOpen) {
        this.closeList();
        return;
      }
      this.listFocus = focus;
      this.listOpen = true;
      window.addEventListener('resize', this.measureList);
      this.$nextTick(() => this.measureList());
    },

    closeList(restoreFocus = false) {
      this.listOpen = false;
      this.listInset = 0;
      window.removeEventListener('resize', this.measureList);
      if (restoreFocus) (this.$refs.listButton as HTMLElement | undefined)?.focus();
    },

    /** Part of the map the list covers: from the list's left edge to the stage's right edge */
    measureList() {
      const list = (this.$refs.list as InstanceType<typeof MapStationList> | undefined)?.panel();
      const stage = this.$refs.stage as HTMLElement | undefined;
      if (!list || !stage) return;
      const inset = stage.getBoundingClientRect().right - list.getBoundingClientRect().left;
      this.listInset = Math.max(0, Math.round(inset));
    },

    /** Phones: the list covers the map, so close it to show the station */
    selectFromList(station: MapStation) {
      this.selected = station;
      if (window.matchMedia('(max-width: 575.98px)').matches) this.closeList();
    },

    /**
     * Load the observations
     * @param background Keep showing the current data while refreshing, ignore failures
     */
    async load(background = false) {
      const request = ++this.request;
      const mode = this.mode;
      clearTimeout(this.timeTimer);
      this.error = false;
      if (!background) {
        this.loading = true;
        this.$loading('maps');
      }
      try {
        let data: ObservationData;
        const range = this.range;
        if (mode === 'hourly' || mode === 'daily' || mode === 'monthly' || mode === 'normals') {
          if (!this.bulkLoader) {
            const { createBulkLoader } = await import('~/components/maps/loadBulk');
            this.bulkLoader ??= markRaw(createBulkLoader());
          }
          const anomalies = mode === 'monthly' && this.anomalies;
          data = await this.bulkLoader.load(mode, range[0], range[1], this.locale, anomalies);
        } else {
          const { loadObservations } = await import('~/components/maps/loadObservations');
          data = await loadObservations(this.locale);
        }
        // A newer load (other mode or day) was started meanwhile
        if (request !== this.request) return;
        const previous = this.loaded?.mode;
        const latest = this.step >= this.steps.length - 1;
        const time = this.time;
        this.data = markRaw(data);
        this.loaded = { mode, from: range[0], to: range[1] };
        this.step = this.initialStep(previous, latest, time);
        // After `loading` is reset (finally)
        if (mode !== 'observations') this.$nextTick(() => this.writeTime());
        // Point the selection to the refreshed station
        if (this.selected) {
          this.selected = data.stations.find((station) => station.id === this.selected!.id) ?? null;
        }
      } catch (error) {
        console.error(error);
        if (!background && request === this.request) this.error = true;
      } finally {
        if (!background && request === this.request) {
          this.loading = false;
          this.$loaded('maps');
        }
      }
    },

    /**
     * Timeline step after loading new data
     * @param previous Mode of the data before
     * @param latest   Whether the last step was selected
     * @param time     Time selected before
     */
    initialStep(previous: MapMode | undefined, latest: boolean, time: number | null): number {
      const steps = this.steps;
      const last = steps.length - 1;
      // Previous / next / playback went on from the day or month before: its last or first step
      const edge = this.edge;
      this.edge = null;
      if (edge && this.loaded?.mode !== 'observations') return edge === 'first' ? 0 : Math.max(0, last);
      // Hour or date from the URL (e.g. a shared link)
      if (this.loaded?.mode !== 'observations' && this.urlTime !== null && steps.includes(this.urlTime)) {
        return steps.indexOf(this.urlTime);
      }
      // Daily / monthly data: the URL names the date or month to show; without data for it yet, the latest one
      if (this.loaded?.mode === 'daily' || this.loaded?.mode === 'monthly') return Math.max(0, last);
      if (this.loaded?.mode === 'normals') return 0;
      if (time === null) return Math.max(0, last);
      if (this.loaded?.mode === 'observations') {
        // Refreshed observations: the same time, unless the latest observations were selected
        return previous === 'observations' && !latest ? Math.max(0, steps.indexOf(time)) : Math.max(0, last);
      }
      // Hourly data of another day: the same hour of the day, to compare days
      const hour = new Date(time).getHours();
      const index = steps.findIndex((step) => new Date(step).getHours() === hour);
      return index >= 0 ? index : Math.max(0, last);
    },

    setMode(mode: string) {
      if (mode === this.mode || !MAP_MODES.find((item) => item.id === mode)?.available) return;
      this.edge = null;
      if (mode === 'normals') {
        // The calendar month of the selected day or month
        const month = this.mode === 'normals' ? undefined : formatNormalsMonth(Number(this.date.slice(5, 7)) - 1);
        this.$router.replace({ query: { ...this.$route.query, mode, month, date: undefined, time: undefined } });
        return;
      }
      // Hourly ↔ daily: the same day; monthly data: its month (from monthly data: the 1st of the month)
      const date = this.mode === 'observations' || this.mode === 'normals' ? this.$route.query.date : this.date;
      const query = {
        ...this.$route.query,
        mode: mode === 'observations' ? undefined : mode,
        // The day applies to hourly, daily and monthly data, the hour only to hourly data
        date: mode === 'observations' ? undefined : mode === 'monthly' && typeof date === 'string' ? date.slice(0, 7) : date,
        time: undefined,
        month: undefined
      };
      this.$router.replace({ query });
    },

    /**
     * Other day. Hourly data: the hour is set once its data is loaded (the same hour of the day,
     * if available). Daily data: the date is selected, after loading its month if needed.
     * Monthly data: the month (YYYY-MM or a date of it), after loading its year if needed.
     */
    setDate(date: string, edge: 'first' | 'last' | null = null) {
      clearTimeout(this.timeTimer);
      this.edge = edge;
      const value = this.mode === 'monthly' ? date.slice(0, 7) : date;
      this.$router.replace({ query: { ...this.$route.query, date: value, time: undefined } });
    },

    /**
     * Timeline before its first step: the last hour of the previous day, date of the previous
     * month or month of the previous year
     */
    previousRange() {
      if (!this.hasPrevious) return;
      if (this.mode === 'monthly') this.setDate(formatMonth(this.range[0] - DAY), 'last');
      else this.setDate(this.mode === 'daily' ? formatUtcDate(this.range[0] - DAY) : shiftDate(this.date, -1), 'last');
    },

    /**
     * Timeline after its last step (also while playing): the first hour of the next day, date of
     * the next month or month of the next year
     */
    nextRange() {
      if (!this.hasNext) return;
      if (this.mode === 'monthly') this.setDate(formatMonth(this.range[1]), 'first');
      else this.setDate(this.mode === 'daily' ? formatUtcDate(this.range[1]) : shiftDate(this.date, 1), 'first');
    },

    /**
     * Selected step → URL. Hourly data: the hour (replaces ?date, which it implies);
     * daily data: the date; monthly data: the month (YYYY-MM); normals: the calendar month (1–12).
     */
    writeTime() {
      const { loaded, time } = this;
      // Only for the loaded day or month: not while another one is loading
      if (this.mode === 'observations' || loaded?.mode !== this.mode || time === null || this.loading) return;
      if (loaded.from !== this.range[0]) return;
      if (loaded.mode === 'normals') {
        const month = formatNormalsMonth(normalsIndex(time, referencePeriod()));
        if (this.$route.query.month !== month) this.$router.replace({ query: { ...this.$route.query, month } });
        return;
      }
      if (loaded.mode === 'daily' || loaded.mode === 'monthly') {
        const date = loaded.mode === 'monthly' ? formatMonth(time) : formatUtcDate(time);
        if (this.$route.query.date !== date) this.$router.replace({ query: { ...this.$route.query, date } });
        return;
      }
      const value = formatHour(time);
      if (this.$route.query.time === value && this.$route.query.date === undefined) return;
      this.$router.replace({ query: { ...this.$route.query, time: value, date: undefined } });
    },

    /** Keep the URL in sync with the map, so it can be shared (replace: no history entry per move) */
    setView(view: MapView) {
      if (sameView(view, this.view) && this.$route.query.zoom !== undefined) return;
      this.$router.replace({ query: { ...this.$route.query, ...viewQuery(view) } });
    },

    /** The user's location: marker there, regional view around it */
    showLocation(lat: number, lon: number) {
      this.$router.replace({ query: { ...this.$route.query, ...locationQuery(lat, lon, 8) } });
    },

    setOverlays(ids: OverlayId[]) {
      this.$router.replace({ query: { ...this.$route.query, layers: overlaysQuery(ids) } });
    },

    setParameter(id: string) {
      this.$router.replace({ query: { ...this.$route.query, parameter: id === DEFAULT_PARAMETER ? undefined : id } });
    },

    formatTime(time: number): string {
      return new Date(time).toLocaleString(this.locale, {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      });
    }
  }
});
</script>

<style lang="scss" scoped>
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

$navbar-height: 61px;

/* Map fills the viewport below the navbar */
.maps-stage {
  position: relative;
  height: calc(100vh - #{$navbar-height});
  height: calc(100dvh - #{$navbar-height});
  min-height: 420px;
  // Leaflet panes use z-index up to 1000: keep them below the overlays and the navbar dropdowns
  isolation: isolate;

  &:fullscreen {
    height: 100%;
    min-height: 0;
  }
}

.maps-station,
.maps-controls,
.maps-overlay {
  position: absolute;
  z-index: 1001;
}

/* Under Leaflet's zoom control (top right); in its place on small screens */
.maps-tools {
  position: absolute;
  display: flex;
  flex-direction: column;
  gap: 10px;
  top: 88px;
  right: 10px;
  z-index: 1001;

  // Left of the open station list (phones: the list covers the map, it closes to show it)
  @include media-breakpoint-up(md) {
    right: calc(10px + var(--list-inset, 0px));
  }

  @include media-breakpoint-down(md) {
    top: 0.6rem;
    right: 0.6rem;
  }

  // Info panel: from the top of the buttons to just above the bottom of the map
  :deep(.map-info-panel) {
    max-height: calc(100vh - #{$navbar-height} - 88px - 1.5rem);
    max-height: calc(100dvh - #{$navbar-height} - 88px - 1.5rem);

    @include media-breakpoint-down(md) {
      max-height: calc(100dvh - #{$navbar-height} - 2.1rem);
    }
  }
}

// Same look as Leaflet's zoom control and the other map buttons
.maps-list-button {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  padding: 0;
  border: 2px solid rgba(0, 0, 0, 0.2);
  border-radius: 4px;
  background: #fff;
  background-clip: padding-box;
  color: var(--ms-ink);
  font-size: 0.85rem;

  &:hover,
  &.open {
    background-color: #f4f4f4;
  }

  &:focus-visible {
    outline: 2px solid var(--ms-primary);
    outline-offset: 1px;
  }
}

/* Parameter picker (left) and timeline (centered), at the bottom */
.maps-controls {
  right: 0.75rem;
  bottom: 1.6rem;
  left: 0.75rem;

  // Centered in the part of the map the station list leaves free
  @include media-breakpoint-up(md) {
    right: calc(0.75rem + var(--list-inset, 0px));
  }

  display: grid;
  // Timeline centered if there's room, otherwise next to the pickers (never over them, e.g.
  // while the station list narrows the map)
  grid-template-columns: minmax(max-content, 1fr) minmax(0, 720px) minmax(0, 1fr);
  align-items: end;
  gap: 0.75rem;
  // The map stays draggable between the controls
  pointer-events: none;

  > * {
    pointer-events: auto;
  }

  // Picker above the full-width timeline
  @include media-breakpoint-down(lg) {
    grid-template-columns: minmax(0, 1fr);
    right: calc(0.6rem + var(--list-inset, 0px));
    left: 0.6rem;
    gap: 3.25rem;
  }

  // Phones: the pickers and the play button in a row, the legend below
  @include media-breakpoint-down(md) {
    // The list covers the whole map
    right: 0.6rem;
    bottom: 1.4rem;
    grid-template-columns: minmax(0, 1fr) auto;
    grid-template-areas:
      'pickers play'
      'legend legend';
    gap: 0.5rem 0.4rem;

    .maps-controls-pickers {
      grid-area: pickers;
    }

    // Parts of the timeline (its own box is dissolved on phones)
    :deep(.map-timeline-bar) {
      grid-area: play;
      pointer-events: auto;
    }

    :deep(.map-legend) {
      grid-area: legend;
      pointer-events: auto;
    }
  }
}

.maps-controls-pickers {
  display: flex;
  flex-direction: column;
  // Same width for both buttons
  align-items: stretch;
  gap: 0.5rem;
  justify-self: start;
  min-width: 0;

  // Side by side above the timeline
  :deep(.map-picker-button) {
    width: 100%;
  }

  // Stacked with the date: the date sets the width, longer names are truncated (width 0 keeps
  // the pickers out of the column's width, min-width fills it again)
  @include media-breakpoint-up(lg) {
    &.has-date > :deep(.map-picker) {
      width: 0;
      min-width: 100%;
    }
  }

  @include media-breakpoint-down(lg) {
    flex-direction: row;
    // Date (hourly and daily data) wraps to a second row on narrow screens
    flex-wrap: wrap;
    align-items: flex-end;
    max-width: 100%;

    :deep(.map-picker-button) {
      width: auto;
    }
  }

  // Phones: one row of compact buttons; the date is picked from the timeline
  @include media-breakpoint-down(md) {
    flex-wrap: nowrap;
    align-items: center;
    gap: 0.4rem;

    > :deep(*) {
      min-width: 0;
    }

    > :deep(.map-date) {
      display: none;
    }
  }
}

.maps-controls-timeline {
  // Room for the time bubble above the bar
  margin-top: 2.75rem;

  @include media-breakpoint-down(lg) {
    margin-top: 0;
  }
}

.maps-station {
  top: 0.75rem;
  left: 0.75rem;
  width: 320px;
  max-width: 100%;
  padding: 0.75rem 0.9rem;
  border: 1px solid var(--ms-border);
  border-radius: var(--ms-radius-lg);
  background: #fff;
  box-shadow: var(--ms-shadow);

  @include media-breakpoint-down(md) {
    // Room for the options button on the right
    right: calc(0.6rem + 42px);
    left: 0.6rem;
    top: 0.6rem;
    width: auto;
    padding: 0.6rem 0.75rem;
  }
}

.maps-station-head {
  display: flex;
  align-items: flex-start;
  gap: 0.6rem;

  .btn-close {
    flex-shrink: 0;
    margin-left: auto;
    font-size: 0.7rem;
  }
}

.maps-station-flag {
  flex-shrink: 0;
  margin-top: 0.2rem;
  border-radius: 2px;
  box-shadow: 0 0 0 1px rgb(0 0 0 / 8%);
  object-fit: cover;
}

.maps-station-name {
  min-width: 0;

  h2 {
    margin: 0;
    overflow: hidden;
    color: var(--ms-ink);
    font-size: 1rem;
    font-weight: 600;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  span {
    color: var(--ms-muted);
    font-size: 0.75rem;
  }

  code {
    color: var(--ms-muted);
    font-family: var(--ms-mono);
  }
}

.maps-station-values {
  display: grid;
  grid-template-columns: 1fr auto;
  // No column gap: the line under the current parameter runs through
  gap: 0.15rem 0;
  margin: 0.65rem 0;
  font-size: 0.85rem;

  dt {
    color: var(--ms-muted);
    font-weight: 400;
  }

  dd {
    margin: 0;
    padding-left: 1rem;
    color: var(--ms-ink);
    font-variant-numeric: tabular-nums;
    font-weight: 500;
    text-align: right;

    small {
      color: var(--ms-subtle);
      font-weight: 400;
    }
  }

  // The parameter shown on the map
  dt.active,
  dd.active {
    padding-bottom: 0.3rem;
    margin-bottom: 0.2rem;
    border-bottom: 1px solid var(--ms-border);
    color: var(--ms-ink);
    font-weight: 600;
  }

  dd.active {
    font-size: 1.15rem;
  }

  // Desktop: the pairs are rows of the grid
  .maps-station-value {
    display: contents;
  }

  // Phones: the current parameter as a row, the others as a compact grid (icon and value)
  @include media-breakpoint-down(md) {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.35rem 0.5rem;
    margin: 0.5rem 0;

    .maps-station-value {
      display: flex;
      align-items: baseline;
      min-width: 0;
      white-space: nowrap;

      &.active {
        grid-column: 1 / -1;
        justify-content: space-between;
        padding-bottom: 0.3rem;
        margin-bottom: 0.1rem;
        border-bottom: 1px solid var(--ms-border);
      }

      &:not(.active) {
        font-size: 0.8rem;

        // The tooltip and screen readers still name the parameter
        .maps-station-label {
          position: absolute;
          width: 1px;
          height: 1px;
          overflow: hidden;
          clip: rect(0 0 0 0);
          white-space: nowrap;
        }

        dd {
          overflow: hidden;
          padding-left: 0;
          text-overflow: ellipsis;
          text-align: left;
        }
      }
    }

    // The row carries the line
    dt.active,
    dd.active {
      padding-bottom: 0;
      margin-bottom: 0;
      border-bottom: 0;
    }
  }
}

.maps-station-icon {
  width: 1rem;
  margin-right: 0.3rem;
  color: var(--ms-subtle);
}

.maps-station-empty {
  margin: 0.65rem 0;
  color: var(--ms-muted);
  font-size: 0.85rem;
}

.maps-station-foot {
  display: grid;
  grid-template-columns: 1fr auto;
  align-items: center;
  gap: 0.15rem 0.5rem;
  color: var(--ms-subtle);
  font-size: 0.75rem;
}

.maps-station-source {
  grid-column: 1 / -1;
}

.maps-station-link {
  /* Right, also without the observation time */
  grid-column: 2;
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  font-size: 0.8rem;
  font-weight: 600;
  text-decoration: none;
  white-space: nowrap;
}

/* Loading, error and empty state */
.maps-overlay {
  top: 50%;
  left: 50%;
  display: flex;
  align-items: center;
  padding: 0.75rem 1.1rem;
  border: 1px solid var(--ms-border);
  border-radius: var(--ms-radius);
  background: rgba(255, 255, 255, 0.96);
  box-shadow: var(--ms-shadow);
  color: var(--ms-text);
  font-size: 0.9rem;
  transform: translate(-50%, -50%);
}

.maps-overlay-error {
  // Centered with left: 50%, so it would only use half of the width
  width: min(420px, calc(100% - 2rem));
}

/* Pinch to zoom on touch screens */
@include media-breakpoint-down(md) {
  :deep(.leaflet-control-zoom) {
    display: none;
  }
}

:deep(.leaflet-top.leaflet-right) {
  margin-top: 0.1rem;
}

// Zoom control and attribution: left of the open station list
@include media-breakpoint-up(md) {
  :deep(.leaflet-right) {
    right: var(--list-inset, 0px);
  }
}

// Above the timeline
:deep(.leaflet-bottom.leaflet-right) {
  z-index: 1002;
}
</style>

<i18n>
{
  "en": {
    "title": "Weather Maps",
    "modes": {
      "observations": "Live",
      "hourly": "Hourly",
      "daily": "Daily",
      "monthly": "Monthly",
      "normals": "Normals"
    },
    "soon": "Soon",
    "beta": "Beta",
    "betaNotes": {
      "observations": "Beta: still in development",
      "hourly": "Beta: from 2026 on",
      "daily": "Beta: from 2026 on",
      "monthly": "Beta: from 1900 on",
      "normals": "Beta: averages {period}"
    },
    "date": "Date",
    "previousDay": "Previous day",
    "nextDay": "Next day",
    "month": "Month",
    "annual": "Year",
    "previousMonth": "Previous month",
    "previousYear": "Previous year",
    "nextYear": "Next year",
    "nextMonth": "Next month",
    "loadingHourly": "Loading hourly data…",
    "noHourlyData": "No hourly data for this parameter",
    "loadingDaily": "Loading daily data…",
    "noDailyData": "No daily data for this parameter",
    "loadingMonthly": "Loading monthly data…",
    "noMonthlyData": "No monthly data for this parameter",
    "loadingNormals": "Calculating the normals…",
    "noNormalsData": "No normals for this parameter",
    "comingSoon": "Coming soon",
    "parameter": "Parameter",
    "params": {
      "temp": "Temperature",
      "tmin": "Minimum Temperature",
      "tmax": "Maximum Temperature",
      "txmn": "Absolute Minimum Temperature",
      "txmx": "Absolute Maximum Temperature",
      "tanm": "Temperature Anomaly",
      "panm": "Precipitation Anomaly",
      "rhum": "Humidity",
      "prcp": "Precipitation",
      "snwd": "Snow Depth",
      "wspd": "Wind Speed",
      "wpgt": "Wind Gust",
      "pres": "Pressure",
      "cldc": "Cloud Cover",
      "tsun": "Sunshine Duration",
      "coco": "Weather Condition"
    },
    "observed": "Observed {time}",
    "source": "Source: {sources} | Sources: {sources}",
    "stationCount": "{count} station | {count} stations",
    "clusterTitle": "{count} weather station | {count} weather stations (average)",
    "viewStation": "Weather station",
    "loadingData": "Loading the latest observations…",
    "noData": "No current observations for this parameter",
    "close": "Close",
    "timeline": {
      "time": "Time",
      "first": "Earliest",
      "previous": "Previous hour",
      "next": "Next hour",
      "play": "Play",
      "pause": "Pause",
      "latest": "Latest observations",
      "now": "Now",
      "localTime": "Local time"
    },
    "legendNote": "Colors of groups of stations show their average. Zoom in for single stations.",
    "anomalyNote": "Deviation from the {period} average",
    "dataset": "Dataset",
    "clusterTitleCommon": "{count} weather station | {count} weather stations (most common)",
    "conditionGroups": {
      "clear": "Clear",
      "fair": "Fair",
      "cloudy": "Cloudy",
      "fog": "Fog",
      "rain": "Rain",
      "sleet": "Freezing rain & sleet",
      "snow": "Snow",
      "thunderstorm": "Thunderstorm & hail",
      "storm": "Storm"
    },
    "conditions": {
      "1": "Clear",
      "2": "Fair",
      "3": "Cloudy",
      "4": "Overcast",
      "5": "Fog",
      "6": "Freezing Fog",
      "7": "Light Rain",
      "8": "Rain",
      "9": "Heavy Rain",
      "10": "Freezing Rain",
      "11": "Heavy Freezing Rain",
      "12": "Sleet",
      "13": "Heavy Sleet",
      "14": "Light Snowfall",
      "15": "Snowfall",
      "16": "Heavy Snowfall",
      "17": "Rain Shower",
      "18": "Heavy Rain Shower",
      "19": "Sleet Shower",
      "20": "Heavy Sleet Shower",
      "21": "Snow Shower",
      "22": "Heavy Snow Shower",
      "23": "Lightning",
      "24": "Hail",
      "25": "Thunderstorm",
      "26": "Heavy Thunderstorm",
      "27": "Storm"
    },
    "options": {
      "title": "Map options",
      "layers": "Map layers",
      "density": "Station density",
      "fewer": "Fewer",
      "more": "More",
      "decimals": "Show decimals"
    },
    "download": {
      "title": "Download map as image",
      "failed": "The map image could not be created"
    },
    "fullscreen": {
      "enter": "Show fullscreen",
      "exit": "Exit fullscreen"
    },
    "info": {
      "title": "About the weather maps",
      "intro": "Observations from thousands of weather stations worldwide, colored by their value.",
      "sections": {
        "datasets": {
          "heading": "Datasets",
          "text": "Live shows the latest observations of the past three days. Hourly and daily show historical data for any day from 2026 on, monthly for any month from 1900 on. Normals show the {period} average of each calendar month and of the year. All datasets are in beta."
        },
        "parameters": {
          "heading": "Parameters",
          "text": "Temperature, humidity, precipitation, snow depth, wind, pressure, cloud cover, sunshine duration and weather condition. Which ones are available depends on the dataset. Units follow your settings. Monthly temperature and precipitation anomalies compare a month with the station's {period} average."
        },
        "timeline": {
          "heading": "Timeline",
          "text": "Step through the hours, days or months, or press play to animate them. The arrows continue into the previous or next day, month or year. Use the date picker to jump to another date. Normals step through the calendar months and the year."
        },
        "stations": {
          "heading": "Stations",
          "text": "Nearby stations are grouped and show their average (weather condition: the most common one). Zoom in for single stations and select one for its details. The map options set how many stations are shown and whether values have decimals."
        },
        "layers": {
          "heading": "Map layers",
          "text": "Satellite clouds, precipitation radar and lightning can be shown with the stations. Switch them on in the map options. They are available for recent times only."
        },
        "download": {
          "heading": "Download & share",
          "text": "Download the current view as an image, with the parameter, time and color scale. The page address keeps the parameter, time and map section, so you can share it."
        }
      }
    },
    "list": {
      "title": "Stations in view",
      "open": "List stations in view",
      "station": "Station",
      "elevation": "Elevation",
      "more": "Show more",
      "empty": "No stations with data in this area",
      "search": "Search stations",
      "noMatch": "No stations match your search"
    },
    "locate": {
      "title": "Show my location",
      "failed": "Your location is not available"
    },
    "layers": {
      "clouds": "Satellite clouds",
      "cloudsInfo": "Worldwide, every 3 hours",
      "radar": "Precipitation radar",
      "radarInfo": "Worldwide, every 10 minutes, last 2 hours",
      "lightning": "Lightning",
      "lightningInfo": "Worldwide (satellites), last 30 minutes",
      "image": "Image from {time}",
      "strikes": "Strikes until {time}",
      "unavailable": "Not available for this time"
    }
  },
  "de": {
    "title": "Wetterkarten",
    "modes": {
      "observations": "Live",
      "hourly": "Stündlich",
      "daily": "Täglich",
      "monthly": "Monatlich",
      "normals": "Normalwerte"
    },
    "soon": "Bald",
    "beta": "Beta",
    "betaNotes": {
      "observations": "Beta: noch in Entwicklung",
      "hourly": "Beta: ab 2026",
      "daily": "Beta: ab 2026",
      "monthly": "Beta: ab 1900",
      "normals": "Beta: Mittel {period}"
    },
    "date": "Datum",
    "previousDay": "Vorheriger Tag",
    "nextDay": "Nächster Tag",
    "month": "Monat",
    "annual": "Jahr",
    "previousMonth": "Vorheriger Monat",
    "previousYear": "Vorheriges Jahr",
    "nextYear": "Nächstes Jahr",
    "nextMonth": "Nächster Monat",
    "loadingHourly": "Stündliche Daten werden geladen…",
    "noHourlyData": "Keine stündlichen Daten für diesen Parameter",
    "loadingDaily": "Tägliche Daten werden geladen…",
    "noDailyData": "Keine täglichen Daten für diesen Parameter",
    "loadingMonthly": "Monatliche Daten werden geladen…",
    "noMonthlyData": "Keine monatlichen Daten für diesen Parameter",
    "loadingNormals": "Normalwerte werden berechnet…",
    "noNormalsData": "Keine Normalwerte für diesen Parameter",
    "comingSoon": "Demnächst verfügbar",
    "parameter": "Parameter",
    "params": {
      "temp": "Temperatur",
      "tmin": "Tiefsttemperatur",
      "tmax": "Höchsttemperatur",
      "txmn": "Absolute Tiefsttemperatur",
      "txmx": "Absolute Höchsttemperatur",
      "tanm": "Temperaturabweichung",
      "panm": "Niederschlagsabweichung",
      "rhum": "Luftfeuchte",
      "prcp": "Niederschlag",
      "snwd": "Schneehöhe",
      "wspd": "Windgeschwindigkeit",
      "wpgt": "Windböen",
      "pres": "Luftdruck",
      "cldc": "Bewölkung",
      "tsun": "Sonnenscheindauer",
      "coco": "Wetterlage"
    },
    "observed": "Beobachtet {time}",
    "source": "Quelle: {sources} | Quellen: {sources}",
    "stationCount": "{count} Station | {count} Stationen",
    "clusterTitle": "{count} Wetterstation | {count} Wetterstationen (Durchschnitt)",
    "viewStation": "Wetterstation",
    "loadingData": "Aktuelle Beobachtungen werden geladen…",
    "noData": "Keine aktuellen Beobachtungen für diesen Parameter",
    "close": "Schließen",
    "timeline": {
      "time": "Zeitpunkt",
      "first": "Frühester Zeitpunkt",
      "previous": "Vorherige Stunde",
      "next": "Nächste Stunde",
      "play": "Abspielen",
      "pause": "Pausieren",
      "latest": "Aktuelle Beobachtungen",
      "now": "Jetzt",
      "localTime": "Ortszeit"
    },
    "legendNote": "Gruppen von Stationen zeigen ihren Durchschnitt. Für einzelne Stationen hineinzoomen.",
    "anomalyNote": "Abweichung vom Mittel {period}",
    "dataset": "Datensatz",
    "clusterTitleCommon": "{count} Wetterstation | {count} Wetterstationen (häufigster Wert)",
    "conditionGroups": {
      "clear": "Klar",
      "fair": "Heiter",
      "cloudy": "Bewölkt",
      "fog": "Nebel",
      "rain": "Regen",
      "sleet": "Gefrierender Regen & Schneeregen",
      "snow": "Schnee",
      "thunderstorm": "Gewitter & Hagel",
      "storm": "Sturm"
    },
    "conditions": {
      "1": "Klar",
      "2": "Heiter",
      "3": "Bewölkt",
      "4": "Bedeckt",
      "5": "Nebel",
      "6": "Gefrierender Nebel",
      "7": "Leichter Regen",
      "8": "Regen",
      "9": "Starker Regen",
      "10": "Gefrierender Regen",
      "11": "Starker gefrierender Regen",
      "12": "Schneeregen",
      "13": "Starker Schneeregen",
      "14": "Leichter Schneefall",
      "15": "Schneefall",
      "16": "Starker Schneefall",
      "17": "Regenschauer",
      "18": "Starker Regenschauer",
      "19": "Schneeregenschauer",
      "20": "Starker Schneeregenschauer",
      "21": "Schneeschauer",
      "22": "Starker Schneeschauer",
      "23": "Blitz",
      "24": "Hagel",
      "25": "Gewitter",
      "26": "Schweres Gewitter",
      "27": "Sturm"
    },
    "options": {
      "title": "Kartenoptionen",
      "layers": "Kartenebenen",
      "density": "Stationsdichte",
      "fewer": "Weniger",
      "more": "Mehr",
      "decimals": "Nachkommastellen anzeigen"
    },
    "download": {
      "title": "Karte als Bild herunterladen",
      "failed": "Das Kartenbild konnte nicht erstellt werden"
    },
    "fullscreen": {
      "enter": "Vollbild anzeigen",
      "exit": "Vollbild beenden"
    },
    "info": {
      "title": "Über die Wetterkarten",
      "intro": "Beobachtungen tausender Wetterstationen weltweit, eingefärbt nach ihrem Wert.",
      "sections": {
        "datasets": {
          "heading": "Datensätze",
          "text": "Live zeigt die neuesten Beobachtungen der letzten drei Tage. Stündlich und Täglich zeigen historische Daten für jeden Tag ab 2026, Monatlich für jeden Monat ab 1900. Normalwerte zeigen das Mittel {period} jedes Kalendermonats und des Jahres. Alle Datensätze sind in der Beta-Phase."
        },
        "parameters": {
          "heading": "Parameter",
          "text": "Temperatur, Luftfeuchtigkeit, Niederschlag, Schneehöhe, Wind, Luftdruck, Bewölkung, Sonnenscheindauer und Wetterlage. Welche verfügbar sind, hängt vom Datensatz ab. Die Einheiten folgen deinen Einstellungen. Monatliche Temperatur- und Niederschlagsabweichungen vergleichen einen Monat mit dem Mittel {period} der Station."
        },
        "timeline": {
          "heading": "Zeitleiste",
          "text": "Gehe Stunde für Stunde, Tag für Tag oder Monat für Monat durch die Daten oder starte die Animation. Die Pfeile führen in den vorherigen oder nächsten Tag, Monat bzw. das vorherige oder nächste Jahr. Mit der Datumsauswahl springst du zu einem anderen Datum. Bei den Normalwerten gehst du durch die Kalendermonate und das Jahr."
        },
        "stations": {
          "heading": "Stationen",
          "text": "Benachbarte Stationen werden gruppiert und zeigen ihren Mittelwert (Wetterlage: die häufigste). Zoome hinein, um einzelne Stationen zu sehen, und wähle eine für Details aus. In den Kartenoptionen legst du fest, wie viele Stationen angezeigt werden und ob Werte Nachkommastellen haben."
        },
        "layers": {
          "heading": "Kartenebenen",
          "text": "Satellitenwolken, Niederschlagsradar und Blitze lassen sich zusammen mit den Stationen anzeigen. Du aktivierst sie in den Kartenoptionen. Sie sind nur für die jüngste Zeit verfügbar."
        },
        "download": {
          "heading": "Herunterladen & teilen",
          "text": "Lade die aktuelle Ansicht als Bild herunter, mit Parameter, Zeitpunkt und Farbskala. Die Adresse der Seite enthält Parameter, Zeitpunkt und Kartenausschnitt, sodass du sie teilen kannst."
        }
      }
    },
    "list": {
      "title": "Stationen im Kartenausschnitt",
      "open": "Stationen im Kartenausschnitt auflisten",
      "station": "Station",
      "elevation": "Höhe",
      "more": "Mehr anzeigen",
      "empty": "Keine Stationen mit Daten in diesem Gebiet",
      "search": "Stationen suchen",
      "noMatch": "Keine Station entspricht der Suche"
    },
    "locate": {
      "title": "Meinen Standort anzeigen",
      "failed": "Ihr Standort ist nicht verfügbar"
    },
    "layers": {
      "clouds": "Satellitenbild (Wolken)",
      "cloudsInfo": "Weltweit, alle 3 Stunden",
      "radar": "Niederschlagsradar",
      "radarInfo": "Weltweit, alle 10 Minuten, letzte 2 Stunden",
      "lightning": "Blitze",
      "lightningInfo": "Weltweit (Satelliten), letzte 30 Minuten",
      "image": "Bild von {time}",
      "strikes": "Blitze bis {time}",
      "unavailable": "Für diesen Zeitpunkt nicht verfügbar"
    }
  },
  "it": {
    "title": "Mappe meteo",
    "modes": {
      "observations": "Live",
      "hourly": "Orario",
      "daily": "Giornaliero",
      "monthly": "Mensile",
      "normals": "Normali"
    },
    "soon": "Presto",
    "beta": "Beta",
    "betaNotes": {
      "observations": "Beta: ancora in fase di sviluppo",
      "hourly": "Beta: dal 2026",
      "daily": "Beta: dal 2026",
      "monthly": "Beta: dal 1900",
      "normals": "Beta: medie {period}"
    },
    "date": "Data",
    "previousDay": "Giorno precedente",
    "nextDay": "Giorno successivo",
    "month": "Mese",
    "annual": "Anno",
    "previousMonth": "Mese precedente",
    "previousYear": "Anno precedente",
    "nextYear": "Anno successivo",
    "nextMonth": "Mese successivo",
    "loadingHourly": "Caricamento dei dati orari…",
    "noHourlyData": "Nessun dato orario per questo parametro",
    "loadingDaily": "Caricamento dei dati giornalieri…",
    "noDailyData": "Nessun dato giornaliero per questo parametro",
    "loadingMonthly": "Caricamento dei dati mensili…",
    "noMonthlyData": "Nessun dato mensile per questo parametro",
    "loadingNormals": "Calcolo dei valori normali…",
    "noNormalsData": "Nessun valore normale per questo parametro",
    "comingSoon": "Prossimamente",
    "parameter": "Parametro",
    "params": {
      "temp": "Temperatura",
      "tmin": "Temperatura minima",
      "tmax": "Temperatura massima",
      "txmn": "Temperatura minima assoluta",
      "txmx": "Temperatura massima assoluta",
      "tanm": "Anomalia di temperatura",
      "panm": "Anomalia di precipitazione",
      "rhum": "Umidità",
      "prcp": "Precipitazioni",
      "snwd": "Neve al suolo",
      "wspd": "Velocità del vento",
      "wpgt": "Raffiche",
      "pres": "Pressione",
      "cldc": "Copertura nuvolosa",
      "tsun": "Durata del soleggiamento",
      "coco": "Condizioni meteo"
    },
    "observed": "Osservato {time}",
    "source": "Fonte: {sources} | Fonti: {sources}",
    "stationCount": "{count} stazione | {count} stazioni",
    "clusterTitle": "{count} stazione meteo | {count} stazioni meteo (media)",
    "viewStation": "Stazione meteo",
    "loadingData": "Caricamento delle ultime osservazioni…",
    "noData": "Nessuna osservazione attuale per questo parametro",
    "close": "Chiudi",
    "timeline": {
      "time": "Ora",
      "first": "Il più vecchio",
      "previous": "Ora precedente",
      "next": "Ora successiva",
      "play": "Riproduci",
      "pause": "Pausa",
      "latest": "Ultime osservazioni",
      "now": "Ora",
      "localTime": "Ora locale"
    },
    "legendNote": "I gruppi di stazioni mostrano la loro media. Ingrandisci per le singole stazioni.",
    "anomalyNote": "Scostamento dalla media {period}",
    "dataset": "Dataset",
    "clusterTitleCommon": "{count} stazione meteo | {count} stazioni meteo (più frequente)",
    "conditionGroups": {
      "clear": "Sereno",
      "fair": "Poco nuvoloso",
      "cloudy": "Nuvoloso",
      "fog": "Nebbia",
      "rain": "Pioggia",
      "sleet": "Pioggia gelata e nevischio",
      "snow": "Neve",
      "thunderstorm": "Temporale e grandine",
      "storm": "Tempesta"
    },
    "conditions": {
      "1": "Sereno",
      "2": "Poco nuvoloso",
      "3": "Nuvoloso",
      "4": "Coperto",
      "5": "Nebbia",
      "6": "Nebbia gelata",
      "7": "Pioggia debole",
      "8": "Pioggia",
      "9": "Pioggia forte",
      "10": "Pioggia gelata",
      "11": "Pioggia gelata forte",
      "12": "Nevischio",
      "13": "Nevischio forte",
      "14": "Neve debole",
      "15": "Neve",
      "16": "Neve forte",
      "17": "Rovescio di pioggia",
      "18": "Forte rovescio di pioggia",
      "19": "Rovescio di nevischio",
      "20": "Forte rovescio di nevischio",
      "21": "Rovescio di neve",
      "22": "Forte rovescio di neve",
      "23": "Fulmini",
      "24": "Grandine",
      "25": "Temporale",
      "26": "Forte temporale",
      "27": "Tempesta"
    },
    "options": {
      "title": "Opzioni mappa",
      "layers": "Livelli della mappa",
      "density": "Densità delle stazioni",
      "fewer": "Meno",
      "more": "Più",
      "decimals": "Mostra decimali"
    },
    "download": {
      "title": "Scarica la mappa come immagine",
      "failed": "Impossibile creare l’immagine della mappa"
    },
    "fullscreen": {
      "enter": "Schermo intero",
      "exit": "Esci da schermo intero"
    },
    "info": {
      "title": "Informazioni sulle mappe meteo",
      "intro": "Osservazioni di migliaia di stazioni meteo in tutto il mondo, colorate in base al loro valore.",
      "sections": {
        "datasets": {
          "heading": "Set di dati",
          "text": "Live mostra le ultime osservazioni degli ultimi tre giorni. Orario e Giornaliero mostrano dati storici per qualsiasi giorno dal 2026, Mensile per qualsiasi mese dal 1900. I valori normali mostrano la media {period} di ogni mese e dell’anno. Tutti i set di dati sono in beta."
        },
        "parameters": {
          "heading": "Parametri",
          "text": "Temperatura, umidità, precipitazioni, altezza della neve, vento, pressione, copertura nuvolosa, durata del soleggiamento e condizioni meteo. La disponibilità dipende dal set di dati. Le unità seguono le tue impostazioni. Le anomalie mensili di temperatura e precipitazione confrontano un mese con la media {period} della stazione."
        },
        "timeline": {
          "heading": "Linea temporale",
          "text": "Scorri ore, giorni o mesi, oppure premi play per animarli. Le frecce proseguono nel giorno, mese o anno precedente o successivo. Usa il selettore di data per passare a un’altra data. Per i valori normali, scorri i mesi e l’anno."
        },
        "stations": {
          "heading": "Stazioni",
          "text": "Le stazioni vicine sono raggruppate e mostrano la loro media (condizioni meteo: la più frequente). Ingrandisci per vedere le singole stazioni e selezionane una per i dettagli. Le opzioni della mappa stabiliscono quante stazioni vengono mostrate e se i valori hanno decimali."
        },
        "layers": {
          "heading": "Livelli della mappa",
          "text": "Nuvole da satellite, radar delle precipitazioni e fulmini possono essere mostrati insieme alle stazioni. Attivali nelle opzioni della mappa. Sono disponibili solo per orari recenti."
        },
        "download": {
          "heading": "Scarica e condividi",
          "text": "Scarica la vista attuale come immagine, con parametro, orario e scala dei colori. L’indirizzo della pagina conserva parametro, orario e area della mappa, quindi puoi condividerlo."
        }
      }
    },
    "list": {
      "title": "Stazioni nella vista",
      "open": "Elenca le stazioni nella vista",
      "station": "Stazione",
      "elevation": "Altitudine",
      "more": "Mostra altro",
      "empty": "Nessuna stazione con dati in quest’area",
      "search": "Cerca stazioni",
      "noMatch": "Nessuna stazione corrisponde alla ricerca"
    },
    "locate": {
      "title": "Mostra la mia posizione",
      "failed": "La tua posizione non è disponibile"
    },
    "layers": {
      "clouds": "Nuvole da satellite",
      "cloudsInfo": "In tutto il mondo, ogni 3 ore",
      "radar": "Radar delle precipitazioni",
      "radarInfo": "In tutto il mondo, ogni 10 minuti, ultime 2 ore",
      "lightning": "Fulmini",
      "lightningInfo": "In tutto il mondo (satelliti), ultimi 30 minuti",
      "image": "Immagine delle {time}",
      "strikes": "Fulmini fino alle {time}",
      "unavailable": "Non disponibile per questo orario"
    }
  },
  "es": {
    "title": "Mapas meteorológicos",
    "modes": {
      "observations": "En vivo",
      "hourly": "Por hora",
      "daily": "Diario",
      "monthly": "Mensual",
      "normals": "Normales"
    },
    "soon": "Pronto",
    "beta": "Beta",
    "betaNotes": {
      "observations": "Beta: todavía en desarrollo",
      "hourly": "Beta: desde 2026",
      "daily": "Beta: desde 2026",
      "monthly": "Beta: desde 1900",
      "normals": "Beta: promedios {period}"
    },
    "date": "Fecha",
    "previousDay": "Día anterior",
    "nextDay": "Día siguiente",
    "month": "Mes",
    "annual": "Año",
    "previousMonth": "Mes anterior",
    "previousYear": "Año anterior",
    "nextYear": "Año siguiente",
    "nextMonth": "Mes siguiente",
    "loadingHourly": "Cargando datos por hora…",
    "noHourlyData": "No hay datos por hora para este parámetro",
    "loadingDaily": "Cargando datos diarios…",
    "noDailyData": "No hay datos diarios para este parámetro",
    "loadingMonthly": "Cargando datos mensuales…",
    "noMonthlyData": "No hay datos mensuales para este parámetro",
    "loadingNormals": "Calculando los valores normales…",
    "noNormalsData": "No hay valores normales para este parámetro",
    "comingSoon": "Próximamente",
    "parameter": "Parámetro",
    "params": {
      "temp": "Temperatura",
      "tmin": "Temperatura mínima",
      "tmax": "Temperatura máxima",
      "txmn": "Temperatura mínima absoluta",
      "txmx": "Temperatura máxima absoluta",
      "tanm": "Anomalía de temperatura",
      "panm": "Anomalía de precipitación",
      "rhum": "Humedad",
      "prcp": "Precipitación",
      "snwd": "Espesor de nieve",
      "wspd": "Velocidad del viento",
      "wpgt": "Ráfagas",
      "pres": "Presión",
      "cldc": "Nubosidad",
      "tsun": "Horas de sol",
      "coco": "Estado del tiempo"
    },
    "observed": "Observado {time}",
    "source": "Fuente: {sources} | Fuentes: {sources}",
    "stationCount": "{count} estación | {count} estaciones",
    "clusterTitle": "{count} estación meteorológica | {count} estaciones meteorológicas (promedio)",
    "viewStation": "Estación meteorológica",
    "loadingData": "Cargando las últimas observaciones…",
    "noData": "No hay observaciones actuales para este parámetro",
    "close": "Cerrar",
    "timeline": {
      "time": "Hora",
      "first": "Más antiguo",
      "previous": "Hora anterior",
      "next": "Hora siguiente",
      "play": "Reproducir",
      "pause": "Pausa",
      "latest": "Últimas observaciones",
      "now": "Ahora",
      "localTime": "Hora local"
    },
    "legendNote": "Los grupos de estaciones muestran su promedio. Acerca el mapa para ver estaciones individuales.",
    "anomalyNote": "Desviación del promedio {period}",
    "dataset": "Conjunto de datos",
    "clusterTitleCommon": "{count} estación meteorológica | {count} estaciones meteorológicas (más frecuente)",
    "conditionGroups": {
      "clear": "Despejado",
      "fair": "Poco nuboso",
      "cloudy": "Nublado",
      "fog": "Niebla",
      "rain": "Lluvia",
      "sleet": "Lluvia helada y aguanieve",
      "snow": "Nieve",
      "thunderstorm": "Tormenta y granizo",
      "storm": "Temporal"
    },
    "conditions": {
      "1": "Despejado",
      "2": "Poco nuboso",
      "3": "Nublado",
      "4": "Cubierto",
      "5": "Niebla",
      "6": "Niebla helada",
      "7": "Lluvia débil",
      "8": "Lluvia",
      "9": "Lluvia fuerte",
      "10": "Lluvia helada",
      "11": "Lluvia helada fuerte",
      "12": "Aguanieve",
      "13": "Aguanieve fuerte",
      "14": "Nevada débil",
      "15": "Nevada",
      "16": "Nevada fuerte",
      "17": "Chubasco",
      "18": "Chubasco fuerte",
      "19": "Chubasco de aguanieve",
      "20": "Chubasco fuerte de aguanieve",
      "21": "Chubasco de nieve",
      "22": "Chubasco fuerte de nieve",
      "23": "Relámpagos",
      "24": "Granizo",
      "25": "Tormenta",
      "26": "Tormenta fuerte",
      "27": "Temporal"
    },
    "options": {
      "title": "Opciones del mapa",
      "layers": "Capas del mapa",
      "density": "Densidad de estaciones",
      "fewer": "Menos",
      "more": "Más",
      "decimals": "Mostrar decimales"
    },
    "download": {
      "title": "Descargar el mapa como imagen",
      "failed": "No se pudo crear la imagen del mapa"
    },
    "fullscreen": {
      "enter": "Pantalla completa",
      "exit": "Salir de pantalla completa"
    },
    "info": {
      "title": "Acerca de los mapas meteorológicos",
      "intro": "Observaciones de miles de estaciones meteorológicas de todo el mundo, coloreadas según su valor.",
      "sections": {
        "datasets": {
          "heading": "Conjuntos de datos",
          "text": "En vivo muestra las últimas observaciones de los tres últimos días. Por hora y Diario muestran datos históricos de cualquier día desde 2026, Mensual de cualquier mes desde 1900. Los valores normales muestran el promedio {period} de cada mes y del año. Todos los conjuntos de datos están en beta."
        },
        "parameters": {
          "heading": "Parámetros",
          "text": "Temperatura, humedad, precipitación, espesor de nieve, viento, presión, nubosidad, horas de sol y estado del tiempo. Los disponibles dependen del conjunto de datos. Las unidades siguen tu configuración. Las anomalías mensuales de temperatura y precipitación comparan un mes con el promedio {period} de la estación."
        },
        "timeline": {
          "heading": "Línea de tiempo",
          "text": "Recorre las horas, los días o los meses, o pulsa reproducir para animarlos. Las flechas continúan en el día, mes o año anterior o siguiente. Usa el selector de fecha para ir a otra fecha. En los valores normales, recorres los meses y el año."
        },
        "stations": {
          "heading": "Estaciones",
          "text": "Las estaciones cercanas se agrupan y muestran su promedio (estado del tiempo: el más frecuente). Acerca el mapa para ver estaciones individuales y selecciona una para ver sus detalles. Las opciones del mapa definen cuántas estaciones se muestran y si los valores tienen decimales."
        },
        "layers": {
          "heading": "Capas del mapa",
          "text": "Las nubes por satélite, el radar de precipitación y los rayos se pueden mostrar junto con las estaciones. Actívalos en las opciones del mapa. Solo están disponibles para horas recientes."
        },
        "download": {
          "heading": "Descargar y compartir",
          "text": "Descarga la vista actual como imagen, con el parámetro, la hora y la escala de colores. La dirección de la página conserva el parámetro, la hora y la zona del mapa, así que puedes compartirla."
        }
      }
    },
    "list": {
      "title": "Estaciones en la vista",
      "open": "Listar las estaciones en la vista",
      "station": "Estación",
      "elevation": "Altitud",
      "more": "Mostrar más",
      "empty": "No hay estaciones con datos en esta zona",
      "search": "Buscar estaciones",
      "noMatch": "Ninguna estación coincide con la búsqueda"
    },
    "locate": {
      "title": "Mostrar mi ubicación",
      "failed": "Tu ubicación no está disponible"
    },
    "layers": {
      "clouds": "Nubes por satélite",
      "cloudsInfo": "Todo el mundo, cada 3 horas",
      "radar": "Radar de precipitación",
      "radarInfo": "Todo el mundo, cada 10 minutos, últimas 2 horas",
      "lightning": "Rayos",
      "lightningInfo": "Todo el mundo (satélites), últimos 30 minutos",
      "image": "Imagen de {time}",
      "strikes": "Rayos hasta las {time}",
      "unavailable": "No disponible para esta hora"
    }
  },
  "nl": {
    "title": "Weerkaarten",
    "modes": {
      "observations": "Live",
      "hourly": "Per uur",
      "daily": "Dagelijks",
      "monthly": "Maandelijks",
      "normals": "Normalen"
    },
    "soon": "Binnenkort",
    "beta": "Bèta",
    "betaNotes": {
      "observations": "Bèta: nog in ontwikkeling",
      "hourly": "Bèta: vanaf 2026",
      "daily": "Bèta: vanaf 2026",
      "monthly": "Bèta: vanaf 1900",
      "normals": "Bèta: gemiddelden {period}"
    },
    "date": "Datum",
    "previousDay": "Vorige dag",
    "nextDay": "Volgende dag",
    "month": "Maand",
    "annual": "Jaar",
    "previousMonth": "Vorige maand",
    "previousYear": "Vorig jaar",
    "nextYear": "Volgend jaar",
    "nextMonth": "Volgende maand",
    "loadingHourly": "Uurgegevens laden…",
    "noHourlyData": "Geen uurgegevens voor deze parameter",
    "loadingDaily": "Daggegevens laden…",
    "noDailyData": "Geen daggegevens voor deze parameter",
    "loadingMonthly": "Maandgegevens laden…",
    "noMonthlyData": "Geen maandgegevens voor deze parameter",
    "loadingNormals": "Normalen worden berekend…",
    "noNormalsData": "Geen normalen voor deze parameter",
    "comingSoon": "Binnenkort beschikbaar",
    "parameter": "Parameter",
    "params": {
      "temp": "Temperatuur",
      "tmin": "Minimumtemperatuur",
      "tmax": "Maximumtemperatuur",
      "txmn": "Absolute minimumtemperatuur",
      "txmx": "Absolute maximumtemperatuur",
      "tanm": "Temperatuurafwijking",
      "panm": "Neerslagafwijking",
      "rhum": "Luchtvochtigheid",
      "prcp": "Neerslag",
      "snwd": "Sneeuwhoogte",
      "wspd": "Windsnelheid",
      "wpgt": "Windstoten",
      "pres": "Luchtdruk",
      "cldc": "Bewolking",
      "tsun": "Zonneschijnduur",
      "coco": "Weersgesteldheid"
    },
    "observed": "Waargenomen {time}",
    "source": "Bron: {sources} | Bronnen: {sources}",
    "stationCount": "{count} station | {count} stations",
    "clusterTitle": "{count} weerstation | {count} weerstations (gemiddelde)",
    "viewStation": "Weerstation",
    "loadingData": "Nieuwste waarnemingen laden…",
    "noData": "Geen actuele waarnemingen voor deze parameter",
    "close": "Sluiten",
    "timeline": {
      "time": "Tijdstip",
      "first": "Vroegste",
      "previous": "Vorig uur",
      "next": "Volgend uur",
      "play": "Afspelen",
      "pause": "Pauzeren",
      "latest": "Nieuwste waarnemingen",
      "now": "Nu",
      "localTime": "Lokale tijd"
    },
    "legendNote": "Groepen stations tonen hun gemiddelde. Zoom in voor afzonderlijke stations.",
    "anomalyNote": "Afwijking van het gemiddelde {period}",
    "dataset": "Dataset",
    "clusterTitleCommon": "{count} weerstation | {count} weerstations (meest voorkomend)",
    "conditionGroups": {
      "clear": "Helder",
      "fair": "Licht bewolkt",
      "cloudy": "Bewolkt",
      "fog": "Mist",
      "rain": "Regen",
      "sleet": "IJzel en natte sneeuw",
      "snow": "Sneeuw",
      "thunderstorm": "Onweer en hagel",
      "storm": "Storm"
    },
    "conditions": {
      "1": "Helder",
      "2": "Licht bewolkt",
      "3": "Bewolkt",
      "4": "Zwaar bewolkt",
      "5": "Mist",
      "6": "Aanvriezende mist",
      "7": "Lichte regen",
      "8": "Regen",
      "9": "Zware regen",
      "10": "IJzel",
      "11": "Zware ijzel",
      "12": "Natte sneeuw",
      "13": "Zware natte sneeuw",
      "14": "Lichte sneeuwval",
      "15": "Sneeuwval",
      "16": "Zware sneeuwval",
      "17": "Regenbui",
      "18": "Zware regenbui",
      "19": "Natte-sneeuwbui",
      "20": "Zware natte-sneeuwbui",
      "21": "Sneeuwbui",
      "22": "Zware sneeuwbui",
      "23": "Bliksem",
      "24": "Hagel",
      "25": "Onweer",
      "26": "Zwaar onweer",
      "27": "Storm"
    },
    "options": {
      "title": "Kaartopties",
      "layers": "Kaartlagen",
      "density": "Stationsdichtheid",
      "fewer": "Minder",
      "more": "Meer",
      "decimals": "Decimalen tonen"
    },
    "download": {
      "title": "Kaart als afbeelding downloaden",
      "failed": "De kaartafbeelding kon niet worden gemaakt"
    },
    "fullscreen": {
      "enter": "Volledig scherm",
      "exit": "Volledig scherm afsluiten"
    },
    "info": {
      "title": "Over de weerkaarten",
      "intro": "Waarnemingen van duizenden weerstations wereldwijd, gekleurd naar hun waarde.",
      "sections": {
        "datasets": {
          "heading": "Datasets",
          "text": "Live toont de nieuwste waarnemingen van de afgelopen drie dagen. Per uur en Dagelijks tonen historische gegevens voor elke dag vanaf 2026, Maandelijks voor elke maand vanaf 1900. Normalen tonen het gemiddelde {period} van elke kalendermaand en van het jaar. Alle datasets zijn in bèta."
        },
        "parameters": {
          "heading": "Parameters",
          "text": "Temperatuur, luchtvochtigheid, neerslag, sneeuwhoogte, wind, luchtdruk, bewolking, zonneschijnduur en weersomstandigheden. Welke beschikbaar zijn, hangt af van de dataset. De eenheden volgen je instellingen. Maandelijkse temperatuur- en neerslagafwijkingen vergelijken een maand met het gemiddelde {period} van het station."
        },
        "timeline": {
          "heading": "Tijdlijn",
          "text": "Stap door de uren, dagen of maanden, of druk op afspelen om ze te animeren. De pijlen gaan verder naar de vorige of volgende dag, maand of het vorige of volgende jaar. Met de datumkiezer spring je naar een andere datum. Bij de normalen stap je door de kalendermaanden en het jaar."
        },
        "stations": {
          "heading": "Stations",
          "text": "Stations die dicht bij elkaar liggen worden gegroepeerd en tonen hun gemiddelde (weersomstandigheden: de meest voorkomende). Zoom in voor afzonderlijke stations en selecteer er een voor details. In de kaartopties stel je in hoeveel stations worden getoond en of waarden decimalen hebben."
        },
        "layers": {
          "heading": "Kaartlagen",
          "text": "Satellietwolken, neerslagradar en bliksem kunnen samen met de stations worden getoond. Zet ze aan in de kaartopties. Ze zijn alleen beschikbaar voor recente tijden."
        },
        "download": {
          "heading": "Downloaden & delen",
          "text": "Download de huidige weergave als afbeelding, met parameter, tijd en kleurenschaal. Het adres van de pagina bewaart parameter, tijd en kaartuitsnede, zodat je het kunt delen."
        }
      }
    },
    "list": {
      "title": "Stations in beeld",
      "open": "Stations in beeld weergeven",
      "station": "Station",
      "elevation": "Hoogte",
      "more": "Meer tonen",
      "empty": "Geen stations met gegevens in dit gebied",
      "search": "Stations zoeken",
      "noMatch": "Geen stations gevonden voor deze zoekopdracht"
    },
    "locate": {
      "title": "Mijn locatie tonen",
      "failed": "Uw locatie is niet beschikbaar"
    },
    "layers": {
      "clouds": "Satellietbeeld (bewolking)",
      "cloudsInfo": "Wereldwijd, elke 3 uur",
      "radar": "Neerslagradar",
      "radarInfo": "Wereldwijd, elke 10 minuten, laatste 2 uur",
      "lightning": "Bliksem",
      "lightningInfo": "Wereldwijd (satellieten), laatste 30 minuten",
      "image": "Beeld van {time}",
      "strikes": "Inslagen tot {time}",
      "unavailable": "Niet beschikbaar voor dit tijdstip"
    }
  },
  "fr": {
    "title": "Cartes météo",
    "modes": {
      "observations": "En direct",
      "hourly": "Horaire",
      "daily": "Quotidien",
      "monthly": "Mensuel",
      "normals": "Normales"
    },
    "soon": "Bientôt",
    "beta": "Bêta",
    "betaNotes": {
      "observations": "Bêta : encore en développement",
      "hourly": "Bêta : à partir de 2026",
      "daily": "Bêta : à partir de 2026",
      "monthly": "Bêta : à partir de 1900",
      "normals": "Bêta : moyennes {period}"
    },
    "date": "Date",
    "previousDay": "Jour précédent",
    "nextDay": "Jour suivant",
    "month": "Mois",
    "annual": "Année",
    "previousMonth": "Mois précédent",
    "previousYear": "Année précédente",
    "nextYear": "Année suivante",
    "nextMonth": "Mois suivant",
    "loadingHourly": "Chargement des données horaires…",
    "noHourlyData": "Aucune donnée horaire pour ce paramètre",
    "loadingDaily": "Chargement des données journalières…",
    "noDailyData": "Aucune donnée journalière pour ce paramètre",
    "loadingMonthly": "Chargement des données mensuelles…",
    "noMonthlyData": "Aucune donnée mensuelle pour ce paramètre",
    "loadingNormals": "Calcul des normales…",
    "noNormalsData": "Aucune normale pour ce paramètre",
    "comingSoon": "Bientôt disponible",
    "parameter": "Paramètre",
    "params": {
      "temp": "Température",
      "tmin": "Température minimale",
      "tmax": "Température maximale",
      "txmn": "Température minimale absolue",
      "txmx": "Température maximale absolue",
      "tanm": "Anomalie de température",
      "panm": "Anomalie de précipitations",
      "rhum": "Humidité",
      "prcp": "Précipitations",
      "snwd": "Hauteur de neige",
      "wspd": "Vitesse du vent",
      "wpgt": "Rafales",
      "pres": "Pression",
      "cldc": "Couverture nuageuse",
      "tsun": "Durée d'ensoleillement",
      "coco": "Conditions météo"
    },
    "observed": "Observé {time}",
    "source": "Source : {sources} | Sources : {sources}",
    "stationCount": "{count} station | {count} stations",
    "clusterTitle": "{count} station météo | {count} stations météo (moyenne)",
    "viewStation": "Station météo",
    "loadingData": "Chargement des dernières observations…",
    "noData": "Aucune observation actuelle pour ce paramètre",
    "close": "Fermer",
    "timeline": {
      "time": "Heure",
      "first": "Le plus ancien",
      "previous": "Heure précédente",
      "next": "Heure suivante",
      "play": "Lecture",
      "pause": "Pause",
      "latest": "Dernières observations",
      "now": "Maintenant",
      "localTime": "Heure locale"
    },
    "legendNote": "Les groupes de stations affichent leur moyenne. Zoomez pour voir chaque station.",
    "anomalyNote": "Écart à la moyenne {period}",
    "dataset": "Jeu de données",
    "clusterTitleCommon": "{count} station météo | {count} stations météo (le plus fréquent)",
    "conditionGroups": {
      "clear": "Dégagé",
      "fair": "Peu nuageux",
      "cloudy": "Nuageux",
      "fog": "Brouillard",
      "rain": "Pluie",
      "sleet": "Pluie verglaçante et neige fondue",
      "snow": "Neige",
      "thunderstorm": "Orage et grêle",
      "storm": "Tempête"
    },
    "conditions": {
      "1": "Dégagé",
      "2": "Peu nuageux",
      "3": "Nuageux",
      "4": "Couvert",
      "5": "Brouillard",
      "6": "Brouillard givrant",
      "7": "Pluie faible",
      "8": "Pluie",
      "9": "Forte pluie",
      "10": "Pluie verglaçante",
      "11": "Forte pluie verglaçante",
      "12": "Neige fondue",
      "13": "Forte neige fondue",
      "14": "Faibles chutes de neige",
      "15": "Chutes de neige",
      "16": "Fortes chutes de neige",
      "17": "Averse de pluie",
      "18": "Forte averse de pluie",
      "19": "Averse de neige fondue",
      "20": "Forte averse de neige fondue",
      "21": "Averse de neige",
      "22": "Forte averse de neige",
      "23": "Éclairs",
      "24": "Grêle",
      "25": "Orage",
      "26": "Orage violent",
      "27": "Tempête"
    },
    "options": {
      "title": "Options de la carte",
      "layers": "Calques de la carte",
      "density": "Densité des stations",
      "fewer": "Moins",
      "more": "Plus",
      "decimals": "Afficher les décimales"
    },
    "download": {
      "title": "Télécharger la carte en image",
      "failed": "L’image de la carte n’a pas pu être créée"
    },
    "fullscreen": {
      "enter": "Plein écran",
      "exit": "Quitter le plein écran"
    },
    "info": {
      "title": "À propos des cartes météo",
      "intro": "Observations de milliers de stations météo dans le monde, colorées selon leur valeur.",
      "sections": {
        "datasets": {
          "heading": "Jeux de données",
          "text": "En direct affiche les dernières observations des trois derniers jours. Horaire et Quotidien affichent des données historiques pour n’importe quel jour depuis 2026, Mensuel pour n’importe quel mois depuis 1900. Les normales montrent la moyenne {period} de chaque mois et de l’année. Tous les jeux de données sont en bêta."
        },
        "parameters": {
          "heading": "Paramètres",
          "text": "Température, humidité, précipitations, hauteur de neige, vent, pression, couverture nuageuse, durée d’ensoleillement et conditions météo. Leur disponibilité dépend du jeu de données. Les unités suivent vos paramètres. Les anomalies mensuelles de température et de précipitations comparent un mois à la moyenne {period} de la station."
        },
        "timeline": {
          "heading": "Chronologie",
          "text": "Parcourez les heures, les jours ou les mois, ou appuyez sur lecture pour les animer. Les flèches continuent vers le jour, le mois ou l’année précédents ou suivants. Utilisez le sélecteur de date pour passer à une autre date. Pour les normales, parcourez les mois et l’année."
        },
        "stations": {
          "heading": "Stations",
          "text": "Les stations proches sont regroupées et affichent leur moyenne (conditions météo : la plus fréquente). Zoomez pour voir les stations individuelles et sélectionnez-en une pour ses détails. Les options de la carte définissent le nombre de stations affichées et si les valeurs ont des décimales."
        },
        "layers": {
          "heading": "Calques",
          "text": "Les nuages satellite, le radar de précipitations et la foudre peuvent être affichés avec les stations. Activez-les dans les options de la carte. Ils ne sont disponibles que pour les heures récentes."
        },
        "download": {
          "heading": "Télécharger et partager",
          "text": "Téléchargez la vue actuelle en image, avec le paramètre, l’heure et l’échelle de couleurs. L’adresse de la page conserve le paramètre, l’heure et la zone de la carte : vous pouvez donc la partager."
        }
      }
    },
    "list": {
      "title": "Stations dans la vue",
      "open": "Lister les stations dans la vue",
      "station": "Station",
      "elevation": "Altitude",
      "more": "Afficher plus",
      "empty": "Aucune station avec des données dans cette zone",
      "search": "Rechercher des stations",
      "noMatch": "Aucune station ne correspond à la recherche"
    },
    "locate": {
      "title": "Afficher ma position",
      "failed": "Votre position n’est pas disponible"
    },
    "layers": {
      "clouds": "Nuages (satellite)",
      "cloudsInfo": "Monde entier, toutes les 3 heures",
      "radar": "Radar des précipitations",
      "radarInfo": "Monde entier, toutes les 10 minutes, 2 dernières heures",
      "lightning": "Foudre",
      "lightningInfo": "Monde entier (satellites), 30 dernières minutes",
      "image": "Image de {time}",
      "strikes": "Impacts jusqu’à {time}",
      "unavailable": "Non disponible pour cette heure"
    }
  },
  "pt": {
    "title": "Mapas meteorológicos",
    "modes": {
      "observations": "Ao vivo",
      "hourly": "Por hora",
      "daily": "Diário",
      "monthly": "Mensal",
      "normals": "Normais"
    },
    "soon": "Em breve",
    "beta": "Beta",
    "betaNotes": {
      "observations": "Beta: ainda em desenvolvimento",
      "hourly": "Beta: a partir de 2026",
      "daily": "Beta: a partir de 2026",
      "monthly": "Beta: a partir de 1900",
      "normals": "Beta: médias {period}"
    },
    "date": "Data",
    "previousDay": "Dia anterior",
    "nextDay": "Dia seguinte",
    "month": "Mês",
    "annual": "Ano",
    "previousMonth": "Mês anterior",
    "previousYear": "Ano anterior",
    "nextYear": "Ano seguinte",
    "nextMonth": "Mês seguinte",
    "loadingHourly": "A carregar dados horários…",
    "noHourlyData": "Sem dados horários para este parâmetro",
    "loadingDaily": "A carregar dados diários…",
    "noDailyData": "Sem dados diários para este parâmetro",
    "loadingMonthly": "A carregar dados mensais…",
    "noMonthlyData": "Sem dados mensais para este parâmetro",
    "loadingNormals": "A calcular as normais…",
    "noNormalsData": "Sem normais para este parâmetro",
    "comingSoon": "Em breve",
    "parameter": "Parâmetro",
    "params": {
      "temp": "Temperatura",
      "tmin": "Temperatura mínima",
      "tmax": "Temperatura máxima",
      "txmn": "Temperatura mínima absoluta",
      "txmx": "Temperatura máxima absoluta",
      "tanm": "Anomalia de temperatura",
      "panm": "Anomalia de precipitação",
      "rhum": "Umidade",
      "prcp": "Precipitação",
      "snwd": "Altura da neve",
      "wspd": "Velocidade do vento",
      "wpgt": "Rajadas",
      "pres": "Pressão",
      "cldc": "Nebulosidade",
      "tsun": "Horas de sol",
      "coco": "Condições do tempo"
    },
    "observed": "Observado {time}",
    "source": "Fonte: {sources} | Fontes: {sources}",
    "stationCount": "{count} estação | {count} estações",
    "clusterTitle": "{count} estação meteorológica | {count} estações meteorológicas (média)",
    "viewStation": "Estação meteorológica",
    "loadingData": "A carregar as últimas observações…",
    "noData": "Sem observações atuais para este parâmetro",
    "close": "Fechar",
    "timeline": {
      "time": "Hora",
      "first": "Mais antigo",
      "previous": "Hora anterior",
      "next": "Hora seguinte",
      "play": "Reproduzir",
      "pause": "Pausar",
      "latest": "Últimas observações",
      "now": "Agora",
      "localTime": "Hora local"
    },
    "legendNote": "Grupos de estações mostram a sua média. Amplie para ver estações individuais.",
    "anomalyNote": "Desvio da média {period}",
    "dataset": "Conjunto de dados",
    "clusterTitleCommon": "{count} estação meteorológica | {count} estações meteorológicas (mais frequente)",
    "conditionGroups": {
      "clear": "Limpo",
      "fair": "Pouco nublado",
      "cloudy": "Nublado",
      "fog": "Nevoeiro",
      "rain": "Chuva",
      "sleet": "Chuva congelante e granizo miúdo",
      "snow": "Neve",
      "thunderstorm": "Trovoada e granizo",
      "storm": "Tempestade"
    },
    "conditions": {
      "1": "Limpo",
      "2": "Pouco nublado",
      "3": "Nublado",
      "4": "Encoberto",
      "5": "Nevoeiro",
      "6": "Nevoeiro gelado",
      "7": "Chuva fraca",
      "8": "Chuva",
      "9": "Chuva forte",
      "10": "Chuva congelante",
      "11": "Chuva congelante forte",
      "12": "Granizo miúdo",
      "13": "Granizo miúdo forte",
      "14": "Neve fraca",
      "15": "Neve",
      "16": "Neve forte",
      "17": "Aguaceiro",
      "18": "Aguaceiro forte",
      "19": "Aguaceiro de granizo miúdo",
      "20": "Aguaceiro forte de granizo miúdo",
      "21": "Aguaceiro de neve",
      "22": "Aguaceiro forte de neve",
      "23": "Relâmpagos",
      "24": "Granizo",
      "25": "Trovoada",
      "26": "Trovoada forte",
      "27": "Tempestade"
    },
    "options": {
      "title": "Opções do mapa",
      "layers": "Camadas do mapa",
      "density": "Densidade de estações",
      "fewer": "Menos",
      "more": "Mais",
      "decimals": "Mostrar casas decimais"
    },
    "download": {
      "title": "Transferir o mapa como imagem",
      "failed": "Não foi possível criar a imagem do mapa"
    },
    "fullscreen": {
      "enter": "Ecrã inteiro",
      "exit": "Sair do ecrã inteiro"
    },
    "info": {
      "title": "Sobre os mapas meteorológicos",
      "intro": "Observações de milhares de estações meteorológicas em todo o mundo, coloridas de acordo com o seu valor.",
      "sections": {
        "datasets": {
          "heading": "Conjuntos de dados",
          "text": "Ao vivo mostra as últimas observações dos últimos três dias. Por hora e Diário mostram dados históricos de qualquer dia a partir de 2026, Mensal de qualquer mês a partir de 1900. As normais mostram a média {period} de cada mês e do ano. Todos os conjuntos de dados estão em beta."
        },
        "parameters": {
          "heading": "Parâmetros",
          "text": "Temperatura, humidade, precipitação, altura da neve, vento, pressão, nebulosidade, duração do sol e condições meteorológicas. Os disponíveis dependem do conjunto de dados. As unidades seguem as suas definições. As anomalias mensais de temperatura e precipitação comparam um mês com a média {period} da estação."
        },
        "timeline": {
          "heading": "Linha do tempo",
          "text": "Percorra as horas, os dias ou os meses, ou prima reproduzir para os animar. As setas continuam para o dia, mês ou ano anterior ou seguinte. Use o seletor de data para ir para outra data. Nas normais, percorre os meses e o ano."
        },
        "stations": {
          "heading": "Estações",
          "text": "As estações próximas são agrupadas e mostram a sua média (condições meteorológicas: a mais frequente). Aproxime o mapa para ver estações individuais e selecione uma para ver os detalhes. As opções do mapa definem quantas estações são mostradas e se os valores têm casas decimais."
        },
        "layers": {
          "heading": "Camadas do mapa",
          "text": "Nuvens de satélite, radar de precipitação e raios podem ser mostrados juntamente com as estações. Ative-os nas opções do mapa. Só estão disponíveis para horas recentes."
        },
        "download": {
          "heading": "Transferir e partilhar",
          "text": "Transfira a vista atual como imagem, com o parâmetro, a hora e a escala de cores. O endereço da página guarda o parâmetro, a hora e a área do mapa, para que o possa partilhar."
        }
      }
    },
    "list": {
      "title": "Estações na vista",
      "open": "Listar as estações na vista",
      "station": "Estação",
      "elevation": "Altitude",
      "more": "Mostrar mais",
      "empty": "Nenhuma estação com dados nesta área",
      "search": "Pesquisar estações",
      "noMatch": "Nenhuma estação corresponde à pesquisa"
    },
    "locate": {
      "title": "Mostrar a minha localização",
      "failed": "A sua localização não está disponível"
    },
    "layers": {
      "clouds": "Nuvens por satélite",
      "cloudsInfo": "Mundo inteiro, a cada 3 horas",
      "radar": "Radar de precipitação",
      "radarInfo": "Mundo inteiro, a cada 10 minutos, últimas 2 horas",
      "lightning": "Raios",
      "lightningInfo": "Mundo inteiro (satélites), últimos 30 minutos",
      "image": "Imagem de {time}",
      "strikes": "Raios até {time}",
      "unavailable": "Não disponível para este horário"
    }
  },
  "ru": {
    "title": "Карты погоды",
    "modes": {
      "observations": "Сейчас",
      "hourly": "По часам",
      "daily": "По дням",
      "monthly": "По месяцам",
      "normals": "Нормы"
    },
    "soon": "Скоро",
    "beta": "Бета",
    "betaNotes": {
      "observations": "Бета: ещё в разработке",
      "hourly": "Бета: с 2026 года",
      "daily": "Бета: с 2026 года",
      "monthly": "Бета: с 1900 года",
      "normals": "Бета: средние за {period}"
    },
    "date": "Дата",
    "previousDay": "Предыдущий день",
    "nextDay": "Следующий день",
    "month": "Месяц",
    "annual": "Год",
    "previousMonth": "Предыдущий месяц",
    "previousYear": "Предыдущий год",
    "nextYear": "Следующий год",
    "nextMonth": "Следующий месяц",
    "loadingHourly": "Загрузка почасовых данных…",
    "noHourlyData": "Нет почасовых данных для этого параметра",
    "loadingDaily": "Загрузка суточных данных…",
    "noDailyData": "Нет суточных данных для этого параметра",
    "loadingMonthly": "Загрузка месячных данных…",
    "noMonthlyData": "Нет месячных данных для этого параметра",
    "loadingNormals": "Расчёт климатических норм…",
    "noNormalsData": "Нет норм для этого параметра",
    "comingSoon": "Скоро появится",
    "parameter": "Параметр",
    "params": {
      "temp": "Температура",
      "tmin": "Минимальная температура",
      "tmax": "Максимальная температура",
      "txmn": "Абсолютный минимум температуры",
      "txmx": "Абсолютный максимум температуры",
      "tanm": "Аномалия температуры",
      "panm": "Аномалия осадков",
      "rhum": "Влажность",
      "prcp": "Осадки",
      "snwd": "Высота снега",
      "wspd": "Скорость ветра",
      "wpgt": "Порывы ветра",
      "pres": "Давление",
      "cldc": "Облачность",
      "tsun": "Продолжительность солнечного сияния",
      "coco": "Погодные условия"
    },
    "observed": "Наблюдение {time}",
    "source": "Источник: {sources} | Источники: {sources}",
    "stationCount": "{count} станция | {count} станций",
    "clusterTitle": "{count} метеостанция | {count} метеостанций (среднее)",
    "viewStation": "Метеостанция",
    "loadingData": "Загрузка последних наблюдений…",
    "noData": "Нет текущих наблюдений для этого параметра",
    "close": "Закрыть",
    "timeline": {
      "time": "Время",
      "first": "Самое раннее",
      "previous": "Предыдущий час",
      "next": "Следующий час",
      "play": "Воспроизвести",
      "pause": "Пауза",
      "latest": "Последние наблюдения",
      "now": "Сейчас",
      "localTime": "Местное время"
    },
    "legendNote": "Группы станций показывают среднее значение. Приблизьте карту, чтобы увидеть отдельные станции.",
    "anomalyNote": "Отклонение от среднего за {period}",
    "dataset": "Набор данных",
    "clusterTitleCommon": "{count} метеостанция | {count} метеостанций (чаще всего)",
    "conditionGroups": {
      "clear": "Ясно",
      "fair": "Малооблачно",
      "cloudy": "Облачно",
      "fog": "Туман",
      "rain": "Дождь",
      "sleet": "Ледяной дождь и мокрый снег",
      "snow": "Снег",
      "thunderstorm": "Гроза и град",
      "storm": "Шторм"
    },
    "conditions": {
      "1": "Ясно",
      "2": "Малооблачно",
      "3": "Облачно",
      "4": "Пасмурно",
      "5": "Туман",
      "6": "Переохлаждённый туман",
      "7": "Небольшой дождь",
      "8": "Дождь",
      "9": "Сильный дождь",
      "10": "Ледяной дождь",
      "11": "Сильный ледяной дождь",
      "12": "Мокрый снег",
      "13": "Сильный мокрый снег",
      "14": "Небольшой снег",
      "15": "Снег",
      "16": "Сильный снег",
      "17": "Ливень",
      "18": "Сильный ливень",
      "19": "Ливневый мокрый снег",
      "20": "Сильный ливневый мокрый снег",
      "21": "Снежный заряд",
      "22": "Сильный снежный заряд",
      "23": "Молния",
      "24": "Град",
      "25": "Гроза",
      "26": "Сильная гроза",
      "27": "Шторм"
    },
    "options": {
      "title": "Настройки карты",
      "layers": "Слои карты",
      "density": "Плотность станций",
      "fewer": "Меньше",
      "more": "Больше",
      "decimals": "Показывать десятичные"
    },
    "download": {
      "title": "Скачать карту как изображение",
      "failed": "Не удалось создать изображение карты"
    },
    "fullscreen": {
      "enter": "Полноэкранный режим",
      "exit": "Выйти из полноэкранного режима"
    },
    "info": {
      "title": "О картах погоды",
      "intro": "Наблюдения тысяч метеостанций по всему миру, окрашенные по их значениям.",
      "sections": {
        "datasets": {
          "heading": "Наборы данных",
          "text": "«Сейчас» показывает последние наблюдения за три дня. «По часам» и «По дням» показывают архивные данные за любой день начиная с 2026 года, «По месяцам» — за любой месяц начиная с 1900 года. Нормы показывают среднее за {period} для каждого месяца и для года. Все наборы данных находятся в бета-версии."
        },
        "parameters": {
          "heading": "Параметры",
          "text": "Температура, влажность, осадки, высота снежного покрова, ветер, давление, облачность, продолжительность солнечного сияния и погодные условия. Доступность зависит от набора данных. Единицы измерения соответствуют вашим настройкам. Месячные аномалии температуры и осадков сравнивают месяц со средним значением станции за {period}."
        },
        "timeline": {
          "heading": "Шкала времени",
          "text": "Переключайте часы, дни или месяцы либо нажмите воспроизведение для анимации. Стрелки переходят к предыдущему или следующему дню, месяцу или году. Чтобы перейти к другой дате, используйте выбор даты. В режиме норм переключаются месяцы и год."
        },
        "stations": {
          "heading": "Станции",
          "text": "Соседние станции объединяются в группы и показывают среднее значение (погодные условия: самые частые). Приблизьте карту, чтобы увидеть отдельные станции, и выберите станцию для подробностей. В настройках карты задаётся количество показываемых станций и отображение десятичных знаков."
        },
        "layers": {
          "heading": "Слои карты",
          "text": "Спутниковые снимки облаков, радар осадков и молнии можно показать вместе со станциями. Включите их в настройках карты. Они доступны только для недавнего времени."
        },
        "download": {
          "heading": "Скачать и поделиться",
          "text": "Скачайте текущий вид как изображение с параметром, временем и цветовой шкалой. Адрес страницы сохраняет параметр, время и участок карты, поэтому им можно поделиться."
        }
      }
    },
    "list": {
      "title": "Станции в области просмотра",
      "open": "Список станций в области просмотра",
      "station": "Станция",
      "elevation": "Высота",
      "more": "Показать ещё",
      "empty": "В этой области нет станций с данными",
      "search": "Поиск станций",
      "noMatch": "Нет станций, соответствующих запросу"
    },
    "locate": {
      "title": "Показать моё местоположение",
      "failed": "Ваше местоположение недоступно"
    },
    "layers": {
      "clouds": "Облака (спутник)",
      "cloudsInfo": "Весь мир, каждые 3 часа",
      "radar": "Осадки (радар)",
      "radarInfo": "Весь мир, каждые 10 минут, последние 2 часа",
      "lightning": "Молнии",
      "lightningInfo": "Весь мир (спутники), последние 30 минут",
      "image": "Снимок от {time}",
      "strikes": "Молнии до {time}",
      "unavailable": "Недоступно для этого времени"
    }
  }
}
</i18n>
