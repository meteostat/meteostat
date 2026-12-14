<template>
  <div v-if="normals?.length && activeParameter" ref="wrapper" class="wrapper">
    <div class="d-flex align-items-center">
      <div class="dropdown">
        <button
          id="dropdownMenuButton"
          class="btn btn-light bg-white dropdown-toggle"
          type="button"
          data-bs-toggle="dropdown"
          aria-expanded="false"
        >
          {{ t(`$params.${activeParameter}`) }}
        </button>
        <ul class="dropdown-menu" aria-labelledby="dropdownMenuButton">
          <li v-for="chart in charts" :key="chart.id">
            <a
              class="dropdown-item"
              :class="{ disabled: !anyColData(chart.params || chart), active: activeParameter === chart.id }"
              @click="setParameter(chart.id)"
            >
              {{ t(`$params.${chart.id}`) }}
            </a>
          </li>
        </ul>
      </div>
      <div class="d-flex align-items-center ms-auto">
        <!-- Reference Periods Dropdown -->
        <div class="dropdown d-inline-block">
          <button
            class="btn btn-light bg-white dropdown-toggle px-4 px-md-3"
            type="button"
            data-bs-toggle="dropdown"
            aria-expanded="false"
          >
            <template v-if="activePeriod === null">{{ t('latest') }}</template>
            <template v-else>{{ activePeriod }} - {{ activePeriod + 29 }}</template>
          </button>
          <ul class="dropdown-menu">
            <li>
              <a :class="{ active: activePeriod === null }" class="dropdown-item" @click="setPeriod(null)">{{
                t('latest')
              }}</a>
            </li>
            <li><hr class="dropdown-divider" /></li>
            <li v-for="period in periods" :key="period.start">
              <a
                :class="{ active: period.start === activePeriod }"
                class="dropdown-item"
                @click="setPeriod(period.start)"
                >{{ period.start }} - {{ period.end }}</a
              >
            </li>
          </ul>
        </div>
      </div>
    </div>
    <!-- Climate summary of the selected period -->
    <div class="row g-2 g-md-3 mt-1">
      <div v-for="kpi in kpis" :key="kpi.id" class="col-6 col-md-3">
        <div
          class="card card-kpi"
          :class="{ 'card-kpi-empty': kpi.value === null }"
          :role="kpi.value === null ? undefined : 'button'"
          @click="kpi.value !== null && setParameter(kpi.chart)"
        >
          <div class="card-body">
            <h5 class="card-title d-flex align-items-center mb-1">
              <template v-if="kpi.value !== null">
                {{ kpi.value }}
                <small class="text-muted fw-light ms-1">{{ kpi.unit }}</small>
              </template>
              <span v-else class="text-muted">{{ t('$phrases.noData') }}</span>
            </h5>
            <div class="d-flex align-items-center">
              <span class="circle" :class="kpi.value !== null ? `circle-${kpi.color}` : 'circle-none'" />
              <small class="card-text text-muted text-truncate" :title="kpi.label">{{ kpi.label }}</small>
            </div>
          </div>
        </div>
      </div>
    </div>
    <div class="mt-4">
      <Chart
        ref="chart"
        :type="getChartConfig(activeParameter).type"
        :data="getChartConfig(activeParameter).data"
        :options="getChartConfig(activeParameter).options"
      />
    </div>
  </div>
  <div v-else-if="normals?.length === 0" role="alert">
    <icon :icon="['fas', 'exclamation-circle']" class="me-1 text-danger" />
    {{ t('$noClimateData') }}
  </div>
  <div v-else role="alert">
    <span class="spinner-border spinner-border-sm text-primary" role="status" aria-hidden="true"></span>
    <span class="ms-2">{{ t('loading') }}</span>
  </div>
</template>

<script lang="ts">
import { defineComponent } from 'vue';
import { useI18n } from 'vue-i18n';
import { Store } from 'pinia';
import { useSettingsStore } from '~/stores/settings';
import { ChartDefinitionInterface } from '~/utils/interfaces';
import { tsTooltips } from '~/components/charts/timeseries.config';
import Chart from '../charts/Chart.vue';
import DataMixin from '../Data.mixin';

/** A climate summary tile; value is null when a parameter lacks data for some months */
interface ClimateKPI {
  id: string;
  chart: string;
  color: string;
  value: string | null;
  unit: string;
  label: string;
}

export default defineComponent({
  name: 'Climate',

  components: {
    Chart
  },

  mixins: [DataMixin],

  props: {
    normals: {
      type: Array,
      default: null
    }
  },

  setup(): Record<string, Store | Array<string> | any> {
    // Translations
    const { t } = useI18n();

    // Store
    const settings = useSettingsStore();

    const charts: Array<Record<string, string | string[]> | string> = [
      {
        id: 'temp',
        params: ['tavg', 'tmin', 'tmax']
      },
      {
        id: 'prcp',
        params: 'prcp'
      },
      {
        id: 'wspd',
        params: 'wspd'
      },
      {
        id: 'pres',
        params: 'pres'
      },
      {
        id: 'tsun',
        params: 'tsun'
      }
    ];

    return {
      t,
      settings,
      charts
    };
  },

  data(): Record<string, any> {
    return {
      meta: {},
      activePeriod: null,
      activeParameter: null
    };
  },

  computed: {
    periods(): Array<Record<string, number>> {
      const periods: Array<Record<string, number>> = [];
      this.normals?.forEach((record: any): void => {
        if (!periods.map((period) => period.start).includes(record.start)) {
          periods.push({
            start: record.start,
            end: record.end
          });
        }
      });
      return periods;
    },

    data(): any {
      let data: Record<string, any> = [];
      if (this.activePeriod === null) {
        this.normals?.forEach((record: any): void => {
          data[record.month - 1] = {
            tavg: record.tavg || data[record.month - 1]?.tavg || null,
            tmin: record.tmin || data[record.month - 1]?.tmin || null,
            tmax: record.tmax || data[record.month - 1]?.tmax || null,
            wspd: record.wspd || data[record.month - 1]?.wspd || null,
            prcp: record.prcp || data[record.month - 1]?.prcp || null,
            pres: record.pres || data[record.month - 1]?.pres || null,
            tsun: record.tsun || data[record.month - 1]?.tsun || null
          };
        });
      } else {
        data = this.normals?.filter((record: any): boolean => {
          return record.start === this.activePeriod;
        });
      }
      return data;
    },

    /**
     * Climate summary of the selected period: annual mean temperature, precipitation,
     * mean wind speed and sunshine hours. A value is null ("No data") unless all
     * 12 months have data.
     */
    kpis(): Array<ClimateKPI> {
      const months = (this.data || [])
        .map((record: any, index: number) => record && { ...record, month: record.month ?? index + 1 })
        .filter(Boolean);
      // Values of a parameter, or null unless all 12 months have data
      const year = (param: string): Array<number> | null => {
        const values = months.map((m: any) => m[param]).filter((v: any) => v !== null && v !== undefined);
        return values.length === 12 ? values.map(Number) : null;
      };
      const sum = (values: Array<number>) => values.reduce((total, v) => total + v, 0);
      const tavg = year('tavg');
      const prcp = year('prcp');
      const wspd = year('wspd');
      const tsun = year('tsun');

      return [
        {
          id: 'tavg',
          chart: 'temp',
          color: 'temp',
          value: tavg && (sum(tavg) / 12).toFixed(1),
          unit: this.settings.units.temp,
          label: this.t('annualTemp')
        },
        {
          id: 'prcp',
          chart: 'prcp',
          color: 'prcp',
          // Whole millimetres, one decimal in inches
          value: prcp && sum(prcp).toFixed(this.settings.imperial ? 1 : 0),
          unit: this.settings.units.prcp,
          label: this.t('annualPrcp')
        },
        {
          id: 'wspd',
          chart: 'wspd',
          color: 'wspd',
          value: wspd && (sum(wspd) / 12).toFixed(1),
          unit: this.settings.units.wspd,
          label: this.t('annualWspd')
        },
        {
          id: 'tsun',
          chart: 'tsun',
          color: 'tsun',
          // Sunshine is recorded in minutes per month
          value: tsun && Math.round(sum(tsun) / 60).toLocaleString(this.$locale),
          unit: 'h',
          label: this.t('annualTsun')
        }
      ];
    },

    /**
     * Configuration for temperature chart
     *
     * @returns {Object} Configuration object
     */
    tempChart(): ChartDefinitionInterface {
      return {
        type: 'line',
        data: {
          labels: [...Array(12).keys()].map((key) => this.t(`$months[${key}]`)),
          datasets: [
            {
              label: this.t('$params.tavg'),
              type: 'line',
              fill: false,
              lineTension: 0.1,
              borderColor: 'rgb(85,85,85)',
              backgroundColor: 'rgb(85,85,85)',
              pointBorderColor: 'rgb(255,255,255)',
              data: this.fetchValues('tavg')
            },
            {
              label: this.t('$params.tmin'),
              type: 'bar',
              backgroundColor: 'rgba(51,122,183,0.8)',
              data: this.fetchValues('tmin')
            },
            {
              label: this.t('$params.tmax'),
              type: 'bar',
              backgroundColor: 'rgba(217,83,79,0.8)',
              data: this.fetchValues('tmax')
            }
          ]
        },
        options: {
          scales: {
            y: {
              title: {
                text: this.settings.units.temp
              }
            }
          },
          plugins: {
            tooltip: tsTooltips
          }
        }
      };
    },

    /**
     * Configuration for precipitation chart
     *
     * @returns {Object} Configuration object
     */
    prcpChart(): ChartDefinitionInterface {
      return {
        type: 'bar',
        data: {
          labels: [...Array(12).keys()].map((key) => this.t(`$months[${key}]`)),
          datasets: [
            {
              label: this.t('$params.prcp'),
              borderWidth: 2,
              borderColor: 'rgb(91,192,222)',
              backgroundColor: 'rgb(91,192,222)',
              data: this.fetchValues('prcp')
            }
          ]
        },
        options: {
          scales: {
            y: {
              title: {
                text: this.settings.units.prcp
              }
            }
          },
          plugins: {
            tooltip: tsTooltips
          }
        }
      };
    },

    /**
     * Configuration for wind speed chart
     *
     * @returns {Object} Configuration object
     */
    wspdChart(): ChartDefinitionInterface {
      return {
        type: 'line',
        data: {
          labels: [...Array(12).keys()].map((key) => this.t(`$months[${key}]`)),
          datasets: [
            {
              label: this.t('$params.wspd'),
              borderWidth: 2,
              borderColor: 'rgb(51,122,183)',
              backgroundColor: 'rgb(51,122,183)',
              fill: false,
              pointBorderColor: 'rgb(255,255,255)',
              pointRadius: 4,
              data: this.fetchValues('wspd')
            }
          ]
        },
        options: {
          scales: {
            y: {
              title: {
                text: this.settings.units.wspd
              }
            }
          },
          plugins: {
            tooltip: tsTooltips
          }
        }
      };
    },

    /**
     * Configuration for air pressure chart
     *
     * @returns {Object} Configuration object
     */
    presChart(): ChartDefinitionInterface {
      return {
        type: 'bar',
        data: {
          labels: [...Array(12).keys()].map((key) => this.t(`$months[${key}]`)),
          datasets: [
            {
              label: this.t('$params.pres'),
              borderWidth: 2,
              borderColor: 'rgb(92,184,92)',
              backgroundColor: 'rgb(92,184,92)',
              fill: false,
              data: this.fetchValues('pres')
            }
          ]
        },
        options: {
          scales: {
            y: {
              title: {
                text: 'hPa'
              },
              beginAtZero: false
            }
          },
          plugins: {
            tooltip: tsTooltips
          }
        }
      };
    },

    /**
     * Configuration for sunshine duration chart
     *
     * @returns {Object} Configuration object
     */
    tsunChart(): ChartDefinitionInterface {
      return {
        type: 'bar',
        data: {
          labels: [...Array(12).keys()].map((key) => this.t(`$months[${key}]`)),
          datasets: [
            {
              label: this.t('$params.tsun'),
              borderWidth: 2,
              borderColor: 'rgb(253,126,20)',
              backgroundColor: 'rgb(253,126,20)',
              data: this.fetchValues('tsun')
            }
          ]
        },
        options: {
          scales: {
            y: {
              title: {
                text: 'm'
              }
            }
          },
          plugins: {
            tooltip: tsTooltips
          }
        }
      };
    }
  },

  methods: {
    setPeriod(period: number): void {
      this.activePeriod = period;
    },

    setParameter(param: string): void {
      this.activeParameter = param;
    },

    getChartConfig(name: string): any {
      return this[`${name}Chart`];
    },

    setInitialChart(): string | void {
      for (let i = 0; i < this.charts.length; i++) {
        const chart = (this.charts as any)[i];
        if (this.anyColData(chart.params)) {
          return (this.activeParameter = chart.id);
        }
      }
    }
  },

  mounted() {
    this.setInitialChart();
  }
});
</script>

<i18n>
{
  "en": {
    "latest": "Latest",
    "$manual": "Climate data describes the typical weather at a location. Climate normals usually cover a period of 30 years. On Meteostat, you can view data for all available reference periods. The individual periods may be inconsistent with each other, as not all statistics were created using the same methods.",
    "$months": [
      "JAN",
      "FEB",
      "MAR",
      "APR",
      "MAY",
      "JUN",
      "JUL",
      "AUG",
      "SEP",
      "OCT",
      "NOV",
      "DEC"
    ],
    "$noClimateData": "Climate data isn't available for this weather station. Please try a different one.",
    "annualTemp": "Annual Temperature",
    "annualPrcp": "Annual Precipitation",
    "annualWspd": "Annual Wind Speed",
    "annualTsun": "Annual Sunshine"
  },
  "de": {
    "latest": "Aktuellste",
    "$manual": "Klimadaten beschreiben das typische Wetter an einem Ort. Klimanormalwerte beziehen sich in der Regel auf einen Zeitraum von 30 Jahren. Bei Meteostat können Sie Daten für alle verfügbaren Referenzzeiträume einsehen. Zwischen den einzelnen Zeiträumen kann es zu Abweichungen kommen, da nicht alle Statistiken mit denselben Methoden erstellt wurden.",
    "$months": [
      "JAN",
      "FEB",
      "MAR",
      "APR",
      "MAI",
      "JUN",
      "JUL",
      "AUG",
      "SEP",
      "OKT",
      "NOV",
      "DEZ"
    ],
    "$noClimateData": "Für diese Wetterstation sind keine Klimadaten verfügbar. Bitte versuchen Sie es mit einer anderen Station.",
    "annualTemp": "Jahresmittel",
    "annualPrcp": "Jahresniederschlag",
    "annualWspd": "Mittlere Windgeschw.",
    "annualTsun": "Sonnenstunden/Jahr"
  },
  "it": {
    "latest": "Più recente",
    "$manual": "I dati climatici descrivono il tempo tipico di una località. I valori normali climatici si riferiscono di solito a un periodo di 30 anni. Su Meteostat puoi consultare i dati di tutti i periodi di riferimento disponibili. Tra i singoli periodi possono esserci incongruenze, poiché non tutte le statistiche sono state elaborate con gli stessi metodi.",
    "$months": [
      "GEN",
      "FEB",
      "MAR",
      "APR",
      "MAG",
      "GIU",
      "LUG",
      "AGO",
      "SET",
      "OTT",
      "NOV",
      "DIC"
    ],
    "$noClimateData": "I dati climatici non sono disponibili per questa stazione meteo. Prova con un'altra stazione.",
    "annualTemp": "Temperatura annua",
    "annualPrcp": "Precipitazioni annue",
    "annualWspd": "Vento medio annuo",
    "annualTsun": "Sole annuo"
  },
  "es": {
    "latest": "Más reciente",
    "$manual": "Los datos climáticos describen el tiempo típico de un lugar. Las normales climáticas suelen abarcar un periodo de 30 años. En Meteostat puedes consultar los datos de todos los periodos de referencia disponibles. Puede haber incoherencias entre los distintos periodos, ya que no todas las estadísticas se elaboraron con los mismos métodos.",
    "$months": [
      "ENE",
      "FEB",
      "MAR",
      "ABR",
      "MAY",
      "JUN",
      "JUL",
      "AGO",
      "SEP",
      "OCT",
      "NOV",
      "DIC"
    ],
    "$noClimateData": "No hay datos climáticos disponibles para esta estación meteorológica. Prueba con otra.",
    "annualTemp": "Temperatura anual",
    "annualPrcp": "Precipitación anual",
    "annualWspd": "Viento medio anual",
    "annualTsun": "Sol anual"
  },
  "nl": {
    "latest": "Meest recent",
    "$manual": "Klimaatgegevens beschrijven het typische weer op een locatie. Klimaatnormalen beslaan meestal een periode van 30 jaar. Op Meteostat kun je gegevens bekijken voor alle beschikbare referentieperioden. Tussen de afzonderlijke perioden kunnen verschillen optreden, omdat niet alle statistieken met dezelfde methoden zijn berekend.",
    "$months": [
      "JAN",
      "FEB",
      "MRT",
      "APR",
      "MEI",
      "JUN",
      "JUL",
      "AUG",
      "SEP",
      "OKT",
      "NOV",
      "DEC"
    ],
    "$noClimateData": "Er zijn geen klimaatgegevens beschikbaar voor dit weerstation. Probeer het opnieuw met een ander station.",
    "annualTemp": "Jaartemperatuur",
    "annualPrcp": "Jaarneerslag",
    "annualWspd": "Gem. windsnelheid",
    "annualTsun": "Zonuren per jaar"
  },
  "fr": {
    "latest": "Plus récente",
    "$manual": "Les données climatiques décrivent le temps typique d'un lieu. Les normales climatiques couvrent généralement une période de 30 ans. Sur Meteostat, vous pouvez consulter les données de toutes les périodes de référence disponibles. Des incohérences peuvent apparaître entre les différentes périodes, car toutes les statistiques n'ont pas été établies selon les mêmes méthodes.",
    "$months": [
      "JAN",
      "FÉV",
      "MAR",
      "AVR",
      "MAI",
      "JUIN",
      "JUIL",
      "AOÛ",
      "SEP",
      "OCT",
      "NOV",
      "DÉC"
    ],
    "$noClimateData": "Aucune donnée climatique n'est disponible pour cette station météo. Veuillez essayer avec une autre station.",
    "annualTemp": "Température annuelle",
    "annualPrcp": "Précipitations/an",
    "annualWspd": "Vent moyen annuel",
    "annualTsun": "Ensoleillement/an"
  },
  "pt": {
    "latest": "Mais recente",
    "$manual": "Os dados climáticos descrevem o tempo típico de um local. As normais climatológicas abrangem normalmente um período de 30 anos. No Meteostat pode consultar os dados de todos os períodos de referência disponíveis. Podem existir incoerências entre os vários períodos, uma vez que nem todas as estatísticas foram elaboradas com os mesmos métodos.",
    "$months": [
      "JAN",
      "FEV",
      "MAR",
      "ABR",
      "MAI",
      "JUN",
      "JUL",
      "AGO",
      "SET",
      "OUT",
      "NOV",
      "DEZ"
    ],
    "$noClimateData": "Não existem dados climáticos disponíveis para esta estação meteorológica. Experimente outra estação.",
    "annualTemp": "Temperatura anual",
    "annualPrcp": "Precipitação anual",
    "annualWspd": "Vento médio anual",
    "annualTsun": "Sol anual"
  },
  "ru": {
    "latest": "Последний",
    "$manual": "Климатические данные описывают типичную погоду в том или ином месте. Климатические нормы обычно рассчитываются за 30-летний период. В Meteostat можно просмотреть данные за все доступные базовые периоды. Между отдельными периодами возможны расхождения, поскольку не вся статистика рассчитывалась одними и теми же методами.",
    "$months": [
      "ЯНВ",
      "ФЕВ",
      "МАР",
      "АПР",
      "МАЙ",
      "ИЮН",
      "ИЮЛ",
      "АВГ",
      "СЕН",
      "ОКТ",
      "НОЯ",
      "ДЕК"
    ],
    "$noClimateData": "Для этой метеостанции нет климатических данных. Пожалуйста, выберите другую.",
    "annualTemp": "Средняя за год",
    "annualPrcp": "Осадки за год",
    "annualWspd": "Средний ветер",
    "annualTsun": "Солнце за год"
  }
}
</i18n>
