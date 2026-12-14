<template>
  <!-- Toolbar -->
  <div class="toolbar">
    <!-- View: charts or table -->
    <div class="view-switch" role="group" :aria-label="t('view')">
      <button
        type="button"
        class="view-switch-option"
        :class="{ active: view === 'charts' }"
        :aria-pressed="view === 'charts'"
        @click="setView('charts')"
      >
        <icon :icon="['fas', 'chart-line']" />
        <span class="d-none d-md-inline">{{ t('charts') }}</span>
      </button>
      <button
        type="button"
        class="view-switch-option"
        :class="{ active: view === 'table' }"
        :aria-pressed="view === 'table'"
        :disabled="!dataCount"
        @click="setView('table')"
      >
        <icon :icon="['fas', 'table']" />
        <span class="d-none d-md-inline">{{ t('table') }}</span>
      </button>
    </div>
    <!-- Slot: toolbar-buttons (place pages: station picker) -->
    <div class="toolbar-extra">
      <slot name="toolbarButtons" />
    </div>
    <!-- Export Button -->
    <button
      class="btn btn-light ms-auto"
      type="button"
      data-bs-toggle="modal"
      data-bs-target="#export-modal"
      :disabled="!dataCount"
      @click="loadExport = true"
    >
      <icon :icon="['fas', 'download']" />
      <span class="d-none d-md-inline ms-2">{{ t('export') }}</span>
    </button>
  </div>

  <!-- Date Range Button: shown on the right of the sub-navbar (LocationNavbar) -->
  <Teleport defer to="#location-bar-actions">
    <button
      v-if="range.start"
      class="btn btn-light date-range-button"
      type="button"
      data-bs-toggle="offcanvas"
      data-bs-target="#dateRange"
      aria-controls="dateRange"
    >
      <icon :icon="['fas', 'calendar-alt']" />
      <span class="d-none d-md-inline ms-2">
        {{ format(range.start, t('dateFormat')) }} - {{ format(range.end, t('dateFormat')) }}
      </span>
    </button>
  </Teleport>

  <!-- Slot: notice above the data (place pages: interpolated point data) -->
  <slot name="notice" :sources="sources" />

  <!-- Help Modal -->
  <Help :text="t('$manual')" />

  <!-- Main Dashboard -->
  <div class="mt-3">
    <!-- Hourly Data -->
    <template v-if="range && mode === 'hourly'">
      <Hourly
        :station="station"
        :lat="lat"
        :lon="lon"
        :alt="alt"
        :range="[format(range.start, 'yyyy-MM-dd'), format(range.end, 'yyyy-MM-dd')]"
        :tz="tz"
        :normals="normals"
        :load-export="loadExport"
        :view="view"
        @loaded="onLoaded"
      />
    </template>

    <!-- Daily Data -->
    <template v-else-if="range && mode === 'daily'">
      <Daily
        :station="station"
        :lat="lat"
        :lon="lon"
        :alt="alt"
        :range="[format(range.start, 'yyyy-MM-dd'), format(range.end, 'yyyy-MM-dd')]"
        :normals="normals"
        :load-export="loadExport"
        :view="view"
        @loaded="onLoaded"
      />
    </template>

    <!-- Ad (Bottom) -->
    <div class="my-3">
      <Ad slot-id="3216865845" />
    </div>

    <!-- Climate Data -->
    <Section id="climate" :title="t('climate')">
      <LoadError v-if="normalsError" @retry="fetchNormalsData" />
      <Climate v-else :key="`${station ?? 'point'}-${normals?.length}`" :normals="normals" />
    </Section>
  </div>

  <!-- Date Range Offcanvas -->
  <div id="dateRange" ref="dateRange" class="offcanvas offcanvas-end" tabindex="-1">
    <div class="offcanvas-header">
      <h5 class="offcanvas-title">
        {{ t('dateRange') }}
      </h5>
      <button type="button" class="btn-close text-reset" data-bs-dismiss="offcanvas" :aria-label="t('close')" />
    </div>
    <div class="offcanvas-body date-range-body">
      <!-- Selected range -->
      <div class="date-range-summary">
        <icon :icon="['fas', 'calendar-alt']" />
        <div>
          <div class="date-range-summary-dates">{{ rangeLabel }}</div>
          <div class="date-range-summary-meta">
            {{ t('$days', rangeDays) }} · {{ mode === 'hourly' ? t('hourlyData') : t('dailyData') }}
          </div>
        </div>
      </div>

      <!-- Calendar -->
      <DatePicker
        ref="calendar"
        v-model.range="range"
        class="date-range-calendar"
        show-weeknumbers="right"
        :locale="t('locale')"
        color="blue"
        :attributes="pickerAttrs"
        expanded
        borderless
        :max-date="addDays(new Date(), 7)"
      />

      <!-- Quick options -->
      <div class="date-range-options">
        <button
          v-for="option in quickRanges"
          :key="option.label"
          type="button"
          class="date-range-option"
          :class="{ active: isActiveRange(option.start, option.end) }"
          @click="setRange(option.start, option.end)"
        >
          {{ option.label }}
        </button>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, defineAsyncComponent, type PropType } from 'vue';
import { useI18n } from 'vue-i18n';
import { useHead } from '@unhead/vue';
import { dashboardTitle } from '~/seo/meta';
import {
  parseISO,
  format,
  differenceInDays,
  subDays,
  addDays,
  subMonths,
  subYears,
  startOfWeek,
  endOfWeek,
  startOfMonth,
  endOfMonth,
  startOfYear,
  endOfYear
} from 'date-fns';
import { useSettingsStore } from '~/stores/settings';
import Help from '~/components/Help.vue';
import Section from '~/components/dashboard/Section.vue';
import LoadError from '~/components/alerts/LoadError.vue';
import { fetchJson } from '~/utils/api';
import { sourceUrl } from '~/utils/source';
import Ad from '~/components/Ad.vue';

/**
 * Async Components
 */
const Hourly = defineAsyncComponent(() => import('./dashboards/Hourly.vue'));
const Daily = defineAsyncComponent(() => import('./dashboards/Daily.vue'));
const Climate = defineAsyncComponent(() => import('./Climate.vue'));

export default defineComponent({
  name: 'Dashboard',

  emits: ['loaded'],

  components: {
    Section,
    LoadError,
    Help,
    Hourly,
    Daily,
    Climate,
    Ad
  },

  props: {
    name: {
      type: String,
      default: null
    },
    // Weather station ID; null: interpolated point data for lat, lon and alt
    station: {
      type: String as PropType<string | null>,
      default: null
    },
    lat: {
      type: Number,
      default: null
    },
    lon: {
      type: Number,
      default: null
    },
    alt: {
      type: Number,
      default: null
    },
    tz: {
      type: String,
      default: null
    }
  },

  setup(props: Record<string, any>): Record<string, any> {
    const { t, locale } = useI18n();
    const settings = useSettingsStore();

    // Meta tags
    useHead({
      title: dashboardTitle(props.name, locale.value)
    });

    return {
      t,
      settings,
      format,
      subDays,
      addDays,
      subMonths,
      subYears,
      startOfWeek,
      endOfWeek,
      startOfMonth,
      endOfMonth,
      startOfYear,
      endOfYear
    };
  },

  data(): Record<string, any> {
    return {
      loadExport: false,
      dataCount: 0,
      /** Point data: IDs of the weather stations it was interpolated from */
      sources: [],
      range: this.getRangeFromQuery(),
      pickerAttrs: [
        {
          key: 'today',
          highlight: {
            color: 'blue',
            fillMode: 'light'
          },
          dates: new Date()
        }
      ],
      normals: null,
      normalsError: false,
      suggestions: [
        // Today
        new Date(),
        // Yesterday
        subDays(new Date(), 1),
        // Last week
        [
          startOfWeek(subDays(new Date(), 7), {
            weekStartsOn: 1
          }),
          endOfWeek(subDays(new Date(), 7), {
            weekStartsOn: 1
          })
        ],
        // Last month
        [startOfMonth(subMonths(new Date(), 1)), endOfMonth(subMonths(new Date(), 1))],
        // Month before last month
        [startOfMonth(subMonths(new Date(), 2)), endOfMonth(subMonths(new Date(), 2))],
        // This month last year
        [startOfMonth(subMonths(new Date(), 12)), endOfMonth(subMonths(new Date(), 12))],
        // Last month a year ago
        [startOfMonth(subMonths(new Date(), 13)), endOfMonth(subMonths(new Date(), 13))],
        // Last year
        [startOfYear(subYears(new Date(), 1)), endOfYear(subYears(new Date(), 1))],
        // Year before last year
        [startOfYear(subYears(new Date(), 2)), endOfYear(subYears(new Date(), 2))]
      ]
    };
  },

  computed: {
    mode(): string {
      const dateDiff = differenceInDays(this.range.end, this.range.start);
      if (dateDiff <= 11) {
        return 'hourly';
      } else {
        return 'daily';
      }
    },

    /** Selected range, localized (e.g. "Nov 15 – 22, 2026") */
    rangeLabel(): string {
      if (!this.range?.start) return '';
      const formatter = new Intl.DateTimeFormat(this.$locale, { dateStyle: 'medium' });
      return formatter.formatRange(this.range.start, this.range.end);
    },

    rangeDays(): number {
      return this.range?.start ? differenceInDays(this.range.end, this.range.start) + 1 : 0;
    },

    /** Quick options of the date range panel */
    quickRanges(): Array<{ label: string; start: Date; end: Date }> {
      const [today, yesterday, lastWeek, lastMonth, ...rest] = this.suggestions;
      const month = new Intl.DateTimeFormat(this.$locale, { month: 'short', year: 'numeric' });
      const range = (label: string, [start, end]: Array<Date>) => ({ label, start, end });
      return [
        range(this.t('today'), [today, today]),
        range(this.t('yesterday'), [yesterday, yesterday]),
        range(this.t('lastWeek'), lastWeek),
        range(this.t('lastMonth'), lastMonth),
        ...rest.slice(0, 3).map((r: Array<Date>) => range(month.format(r[0]), r)),
        ...rest.slice(3).map((r: Array<Date>) => range(String(r[0].getFullYear()), r))
      ];
    },

    view(): 'charts' | 'table' {
      return this.$route.query.view === 'table' ? 'table' : 'charts';
    }
  },

  watch: {
    // The sections changed: let the page rebuild the section bar
    view(): void {
      this.$nextTick(() => this.$emit('loaded'));
    },

    range(): void {
      // Set URL parameter
      if (['Station', 'Place'].includes(this.$route.name as string)) {
        this.$router.push({
          query: this.getUpdatedQuery()
        });
        // Hide offcanvas
        this.$bs.Offcanvas.default.getInstance(this.$refs.dateRange)?.hide();
      }
    },

    '$route.query.t': {
      handler() {
        const range = this.getRangeFromQuery();
        if (
          this.range?.start?.toDateString() !== range?.start?.toDateString() ||
          this.range?.end?.toDateString() !== range?.end?.toDateString()
        ) {
          this.range = range;
          (this.$refs as any).calendar?.move(range.start);
        }
      }
    }
  },

  mounted() {
    this.fetchNormalsData();
    // Set URL parameter
    const rawQuery = {
      ...this.getUpdatedQuery(),
      s: this.$route.name === 'Place' ? (this.station ?? undefined) : undefined
    };
    const query = Object.keys(rawQuery)
      .sort()
      .reduce((res: Record<string, string>, key: string) => ((res[key] = rawQuery[key]), res), {});
    // Update
    if (this.$route.query.t) {
      this.$router.push({ query });
    } else {
      this.$router.replace({ query });
    }
  },

  methods: {
    /**
     * Fetch climate normals data
     */
    async fetchNormalsData(): Promise<void> {
      // URL
      let url = sourceUrl(this.$api, 'normals', this.station, { lat: this.lat, lon: this.lon, alt: this.alt });
      // Imperial units?
      if (this.settings.imperial) {
        url += '&units=imperial';
      }
      // Fetch data
      this.normalsError = false;
      try {
        this.normals = (await fetchJson(url)).data;
      } catch {
        this.normalsError = true;
      }
    },

    getUpdatedQuery(): any {
      return {
        ...this.$route.query,
        t: `${format(this.range.start, 'yyyy-MM-dd')}/${format(this.range.end, 'yyyy-MM-dd')}`
      };
    },

    getRangeFromQuery(): Record<string, Date> {
      const t = this.$route.query.t as string;
      let start, end;
      if (t) {
        start = parseISO(t.substring(0, 10));
        end = parseISO(t.substring(11, 22));
      } else {
        start = subDays(new Date(), 14);
        end = subDays(new Date(), 7);
      }
      return { start, end };
    },

    isActiveRange(start: Date, end: Date): boolean {
      return (
        this.range?.start?.toDateString() === start.toDateString() &&
        this.range?.end?.toDateString() === end.toDateString()
      );
    },

    setRange(start: Date, end: Date): void {
      // Change range
      this.range = {
        start,
        end
      };
      // Change calendar month
      (this.$refs as any).calendar?.move(start);
    },

    /** Switch between charts and table; the view is kept in the URL (?view=table) */
    setView(view: 'charts' | 'table'): void {
      if (view === this.view) return;
      this.$router.replace({ query: { ...this.$route.query, view: view === 'table' ? 'table' : undefined } });
    },

    onLoaded(dataCount: number, sources: Array<string> = []): void {
      this.dataCount = dataCount;
      this.sources = sources;
      this.$emit('loaded');
    }
  }
});
</script>

<style lang="scss">
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';
@import '~/style/toolbar.scss';
@import '~/style/calendar.scss';

// Place pages fill this slot (station picker); hide it elsewhere
.toolbar-extra {
  display: flex;
  // Shrink on narrow phones (the station name truncates) instead of overflowing the toolbar
  min-width: 0;

  &:empty {
    display: none;
  }
}

.toolbar > .view-switch,
.toolbar > .btn {
  flex-shrink: 0;
}

/* Date range panel */
.date-range-body {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  padding: 1.25rem;
}

.date-range-summary {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  padding: 0.85rem 1rem;
  border: 1px solid rgba(var(--ms-primary-rgb), 0.2);
  border-radius: 12px;
  background: rgba(var(--ms-primary-rgb), 0.05);

  > svg {
    flex-shrink: 0;
    color: $primary;
    font-size: 1.1rem;
  }

  &-dates {
    color: var(--ms-ink);
    font-size: 1rem;
    font-weight: 600;
    letter-spacing: -0.01em;
  }

  &-meta {
    color: var(--ms-muted);
    font-size: 0.8rem;
  }
}

// v-calendar, themed like the other date pickers (style/calendar.scss)
.date-range-calendar.vc-container,
.date-range-calendar .vc-blue {
  @include calendar-theme;
}

.date-range-calendar.vc-container {
  @include calendar-layout;

  padding: 0.5rem 0.25rem 0.75rem;
  border: 1px solid var(--ms-border) !important;
  border-radius: 12px;
}

.date-range-options {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.5rem;
}

.date-range-option {
  height: 38px;
  padding: 0 0.5rem;
  overflow: hidden;
  border: 1px solid var(--ms-border);
  border-radius: 10px;
  background: #fff;
  color: var(--ms-text);
  font-size: 0.875rem;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
  transition:
    border-color 0.15s,
    background 0.15s,
    color 0.15s;

  &:hover {
    border-color: var(--ms-border-strong);
    background: var(--ms-surface);
    color: var(--ms-ink);
  }

  &.active {
    border-color: rgba(var(--ms-primary-rgb), 0.5);
    background: rgba(var(--ms-primary-rgb), 0.08);
    color: $primary;
  }
}

/* Charts / table switch (segmented control) */
.view-switch {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  height: 38px;
  padding: 3px;
  border: 1px solid var(--ms-border);
  border-radius: 10px;
  background: var(--ms-surface-2);

  &-option {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    height: 100%;
    padding: 0 0.75rem;
    border: 0;
    border-radius: 7px;
    background: transparent;
    color: var(--ms-muted);
    font-size: 0.875rem;
    font-weight: 500;
    transition:
      background 0.15s,
      color 0.15s,
      box-shadow 0.15s;

    svg {
      color: var(--ms-subtle);
    }

    &:hover:not(:disabled) {
      color: var(--ms-ink);
    }

    &.active {
      background: #fff;
      color: var(--ms-ink);
      box-shadow:
        0 1px 2px rgba(15, 27, 45, 0.08),
        0 0 0 1px rgba(15, 27, 45, 0.04);

      svg {
        color: $primary;
      }
    }

    &:disabled {
      opacity: 0.5;
    }
  }
}
</style>

<i18n>
{
  "en": {
    "$manual": "Historical weather data is available in hourly and daily resolution. For date ranges of up to twelve days, hourly data is shown. For longer periods, Meteostat switches to daily data. Please note that hourly and daily data do not always match, as they may be based on different aggregation methods and levels of detail.",
    "dateRange": "Date Range",
    "today": "Today",
    "yesterday": "Yesterday",
    "lastWeek": "Last Week",
    "lastMonth": "Last Month",
    "charts": "Charts",
    "table": "Table",
    "view": "View",
    "$days": "{n} day | {n} days",
    "hourlyData": "Hourly data",
    "dailyData": "Daily data"
  },
  "de": {
    "$manual": "Historische Wetterdaten sind in stündlicher und täglicher Auflösung verfügbar. Für Zeiträume bis zu zwölf Tagen werden stündliche Daten angezeigt. Bei längeren Zeiträumen wechselt Meteostat zu Tageswerten. Bitte beachten Sie, dass stündliche und tägliche Daten nicht immer übereinstimmen, da sie auf unterschiedlichen Aggregationsmethoden und Detailstufen beruhen können.",
    "dateRange": "Zeitraum",
    "today": "Heute",
    "yesterday": "Gestern",
    "lastWeek": "Letzte Woche",
    "lastMonth": "Letzter Monat",
    "charts": "Diagramme",
    "table": "Tabelle",
    "view": "Ansicht",
    "$days": "{n} Tag | {n} Tage",
    "hourlyData": "Stündliche Daten",
    "dailyData": "Tägliche Daten"
  },
  "it": {
    "$manual": "I dati meteo storici sono disponibili con risoluzione oraria e giornaliera. Per intervalli fino a dodici giorni vengono mostrati i dati orari. Per periodi più lunghi, Meteostat passa ai dati giornalieri. Tieni presente che i dati orari e giornalieri non sempre coincidono, poiché possono basarsi su metodi di aggregazione e livelli di dettaglio diversi.",
    "dateRange": "Intervallo di date",
    "today": "Oggi",
    "yesterday": "Ieri",
    "lastWeek": "Settimana scorsa",
    "lastMonth": "Mese scorso",
    "charts": "Grafici",
    "table": "Tabella",
    "view": "Vista",
    "$days": "{n} giorno | {n} giorni",
    "hourlyData": "Dati orari",
    "dailyData": "Dati giornalieri"
  },
  "es": {
    "$manual": "Los datos meteorológicos históricos están disponibles con resolución horaria y diaria. Para periodos de hasta doce días se muestran datos horarios. Para periodos más largos, Meteostat cambia a datos diarios. Ten en cuenta que los datos horarios y diarios no siempre coinciden, ya que pueden basarse en métodos de agregación y niveles de detalle diferentes.",
    "dateRange": "Rango de fechas",
    "today": "Hoy",
    "yesterday": "Ayer",
    "lastWeek": "Semana pasada",
    "lastMonth": "Mes pasado",
    "charts": "Gráficos",
    "table": "Tabla",
    "view": "Vista",
    "$days": "{n} día | {n} días",
    "hourlyData": "Datos horarios",
    "dailyData": "Datos diarios"
  },
  "nl": {
    "$manual": "Historische weergegevens zijn beschikbaar per uur en per dag. Voor periodes tot twaalf dagen worden uurgegevens getoond. Bij langere periodes schakelt Meteostat over op daggegevens. Houd er rekening mee dat uur- en daggegevens niet altijd overeenkomen, omdat ze op verschillende aggregatiemethoden en detailniveaus kunnen berusten.",
    "dateRange": "Datumbereik",
    "today": "Vandaag",
    "lastWeek": "Vorige week",
    "lastMonth": "Vorige maand",
    "yesterday": "Gisteren",
    "charts": "Grafieken",
    "table": "Tabel",
    "view": "Weergave",
    "$days": "{n} dag | {n} dagen",
    "hourlyData": "Uurgegevens",
    "dailyData": "Daggegevens"
  },
  "fr": {
    "$manual": "Les données météo historiques sont disponibles en résolution horaire et journalière. Pour les périodes allant jusqu'à douze jours, les données horaires sont affichées. Pour les périodes plus longues, Meteostat passe aux données journalières. Veuillez noter que les données horaires et journalières ne concordent pas toujours, car elles peuvent reposer sur des méthodes d'agrégation et des niveaux de détail différents.",
    "dateRange": "Plage de dates",
    "today": "Aujourd'hui",
    "yesterday": "Hier",
    "lastWeek": "Semaine dernière",
    "lastMonth": "Mois dernier",
    "charts": "Graphiques",
    "table": "Tableau",
    "view": "Affichage",
    "$days": "{n} jour | {n} jours",
    "hourlyData": "Données horaires",
    "dailyData": "Données journalières"
  },
  "pt": {
    "$manual": "Os dados meteorológicos históricos estão disponíveis com resolução horária e diária. Para períodos até doze dias são apresentados dados horários. Para períodos mais longos, o Meteostat passa a apresentar dados diários. Tenha em atenção que os dados horários e diários nem sempre coincidem, pois podem basear-se em métodos de agregação e níveis de detalhe diferentes.",
    "dateRange": "Intervalo de datas",
    "today": "Hoje",
    "yesterday": "Ontem",
    "lastWeek": "Semana passada",
    "lastMonth": "Mês passado",
    "charts": "Gráficos",
    "table": "Tabela",
    "view": "Visualização",
    "$days": "{n} dia | {n} dias",
    "hourlyData": "Dados horários",
    "dailyData": "Dados diários"
  },
  "ru": {
    "$manual": "Исторические данные о погоде доступны с почасовым и суточным разрешением. Для периодов до двенадцати дней показываются почасовые данные. Для более длинных периодов Meteostat переключается на суточные данные. Обратите внимание, что почасовые и суточные данные не всегда совпадают, так как могут основываться на разных методах агрегирования и уровнях детализации.",
    "dateRange": "Диапазон дат",
    "today": "Сегодня",
    "yesterday": "Вчера",
    "lastWeek": "Прошлая неделя",
    "lastMonth": "Прошлый месяц",
    "charts": "Графики",
    "table": "Таблица",
    "view": "Вид",
    "$days": "Дней: {n}",
    "hourlyData": "Почасовые данные",
    "dailyData": "Суточные данные"
  }
}
</i18n>
