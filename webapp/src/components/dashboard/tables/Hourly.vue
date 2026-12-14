<template>
  <div class="data-view">
    <div ref="scroller" class="table-responsive">
      <table class="table table-hover align-middle mb-0">
        <thead>
          <tr>
            <th
              v-for="column in columns"
              :key="column.key"
              :class="{ 'font-monospace': !column.abbr }"
              scope="col"
              @click="sortBy(column.key)"
              v-tooltip="{ title: column.name || t(`$params.${column.key}`), trigger: 'hover' }"
            >
              {{ column.abbr || column.key.toUpperCase() }}
              <icon v-if="sort.column === column.key && sort.asc" :icon="['fas', 'arrow-up']" class="ms-1" />
              <icon v-if="sort.column === column.key && !sort.asc" :icon="['fas', 'arrow-down']" class="ms-1" />
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, index) in rows" :key="index">
            <th scope="row">
              {{ format(parseISO(row.time), 'yyyy-MM-dd') }}
            </th>
            <th scope="row">
              {{ format(parseISO(row.time), 'HH') }}
            </th>
            <td>
              <template v-if="row.coco">
                <i :class="`wi wi-${getWeatherIcon(row.coco)}`" />
              </template>
              <span v-else class="text-muted">
                <i class="wi wi-na" />
              </span>
            </td>
            <td>
              <template v-if="row.temp !== null">
                {{ row.temp }}
                <span class="text-muted">{{ settings.units.temp }}</span>
              </template>
              <span v-else class="text-muted">—</span>
            </td>
            <td>
              <template v-if="row.dwpt !== null">
                {{ row.dwpt }}
                <span class="text-muted">{{ settings.units.temp }}</span>
              </template>
              <span v-else class="text-muted">—</span>
            </td>
            <td>
              <template v-if="row.tsun !== null">
                {{ row.tsun }}
                <span class="text-muted">m</span>
              </template>
              <span v-else class="text-muted">—</span>
            </td>
            <td>
              <template v-if="row.prcp !== null">
                {{ row.prcp }}
                <span class="text-muted">{{ settings.units.prcp }}</span>
              </template>
              <span v-else class="text-muted">—</span>
            </td>
            <td>
              <template v-if="row.snow !== null">
                {{ row.snow }}
                <span class="text-muted">{{ settings.units.prcp }}</span>
              </template>
              <span v-else class="text-muted">—</span>
            </td>
            <td>
              <template v-if="row.wdir !== null">
                <i :class="`wi wi-wind from-${row.wdir}-deg`" />
              </template>
              <span v-else class="text-muted">
                <i class="wi wi-na" />
              </span>
            </td>
            <td>
              <template v-if="row.wspd !== null">
                {{ row.wspd }}
                <span class="text-muted">{{ settings.units.wspd }}</span>
              </template>
              <span v-else class="text-muted">—</span>
            </td>
            <td>
              <template v-if="row.wpgt !== null">
                {{ row.wpgt }}
                <span class="text-muted">{{ settings.units.wspd }}</span>
              </template>
              <span v-else class="text-muted">—</span>
            </td>
            <td>
              <template v-if="row.pres !== null">
                {{ row.pres }}
                <span class="text-muted">hPa</span>
              </template>
              <span v-else class="text-muted">—</span>
            </td>
            <td>
              <template v-if="row.rhum !== null">
                {{ row.rhum }}
                <span class="text-muted">%</span>
              </template>
              <span v-else class="text-muted">—</span>
            </td>
          </tr>
        </tbody>
      </table>
      <!-- Reaching this loads the next rows -->
      <div ref="end" aria-hidden="true" />
    </div>
    <div class="d-flex align-items-center mt-3">
      <a class="btn btn-light" role="button" target="_blank" href="/docs/formats#meteorological-parameters">
        <icon :icon="['fas', 'question-circle']" />
        <span class="d-none d-md-inline-block ms-2">{{ t('documentation') }}</span>
      </a>
    </div>
  </div>
</template>

<script lang="ts">
import { useI18n } from 'vue-i18n';
import { parseISO, format } from 'date-fns';
import { Store } from 'pinia';
import { useSettingsStore } from '~/stores/settings';
import { conditionIcon } from '~/utils/conditions';

export default {
  name: 'HourlyTable',

  props: {
    data: {
      type: Array,
      required: true
    },
    display: {
      type: Number,
      default: 24
    }
  },

  setup(): Record<string, Store | any> {
    const { t } = useI18n();
    const settings = useSettingsStore();

    return { t, parseISO, format, settings };
  },

  data(): Record<string, any> {
    return {
      observer: null as IntersectionObserver | null,
      columns: [
        {
          name: this.t('$params.date'),
          abbr: this.t('$params.date'),
          key: 'time'
        },
        {
          name: this.t('$params.time'),
          abbr: 'H',
          key: 'time'
        },
        {
          key: 'coco'
        },
        {
          key: 'temp'
        },
        {
          key: 'dwpt'
        },
        {
          key: 'tsun'
        },
        {
          name: `${this.t('$params.prcp')} (1H)`,
          key: 'prcp'
        },
        {
          key: 'snow'
        },
        {
          key: 'wdir'
        },
        {
          key: 'wspd'
        },
        {
          key: 'wpgt'
        },
        {
          key: 'pres'
        },
        {
          key: 'rhum'
        }
      ],
      count: this.display,
      sort: {
        column: '',
        asc: true
      }
    };
  },

  computed: {
    rows(): Array<Record<string, number>> {
      // Get table data
      let data: Array<Record<string, number>> = JSON.parse(JSON.stringify(this.data));
      // Sort
      if (this.sort.column !== null) {
        data = data.sort((a: any, b: any) => {
          if (this.sort.asc === true) {
            return this.sort.column === 'time'
              ? a.time.localeCompare(b.time)
              : a[this.sort.column] - b[this.sort.column];
          } else {
            return this.sort.column === 'time'
              ? b.time.localeCompare(a.time)
              : b[this.sort.column] - a[this.sort.column];
          }
        });
      }
      // Return count
      return data.slice(0, this.count);
    }
  },

  mounted(): void {
    this.observeEnd();
  },

  beforeUnmount(): void {
    this.observer?.disconnect();
  },

  methods: {
    sortBy(key: string): void {
      if (this.sort.column === key) {
        this.sort.asc = !this.sort.asc;
      } else {
        this.sort.column = key;
      }
    },
    /** Load the next rows when the end of the table scrolls into view */
    observeEnd(): void {
      const end = this.$refs.end as HTMLElement | undefined;
      if (!end) return;
      this.observer?.disconnect();
      this.observer = new IntersectionObserver(
        (entries) => {
          if (!entries[0]?.isIntersecting || this.count >= this.data.length) return;
          this.showMore();
          // Still in view after rendering (short rows)? Observing again reports it once more
          this.$nextTick(() => {
            this.observer?.unobserve(end);
            this.observer?.observe(end);
          });
        },
        { root: this.$refs.scroller as HTMLElement, rootMargin: '0px 0px 200px 0px' }
      );
      this.observer.observe(end);
    },

    showMore(): void {
      this.count += this.display;
    },
    getWeatherIcon(code: number): string {
      return conditionIcon(code);
    }
  }
};
</script>

<style lang="scss" scoped>
/* Scrolls inside the card; the header row stays visible */
.table-responsive {
  max-height: 70vh;
  border: 1px solid var(--ms-border);
  border-radius: 12px;
}

table {
  --bs-table-hover-bg: var(--ms-surface);
  font-variant-numeric: tabular-nums;

  thead th {
    position: sticky;
    top: 0;
    z-index: 1;
    padding: 0.65rem 0.6rem;
    border-bottom: 1px solid var(--ms-border);
    background: var(--ms-surface);
    color: var(--ms-muted);
    font-size: 0.72rem;
    font-weight: 600;
    text-align: center;
    white-space: nowrap;
    cursor: pointer;
    user-select: none;

    &:hover {
      color: var(--ms-ink);
    }
  }

  td,
  tbody th {
    padding: 0.6rem 0.6rem;
    border-color: var(--ms-border);
    color: var(--ms-text);
    font-size: 0.875rem;
    font-weight: normal;
    text-align: center;
    white-space: nowrap;

    i {
      font-size: 1.2rem;
    }

    .text-muted {
      color: var(--ms-subtle) !important;
      font-size: 0.8em;
    }
  }

  tbody tr:last-child > * {
    border-bottom: 0;
  }

  // Date and hour columns
  tbody th {
    color: var(--ms-ink);
    font-weight: 500;
  }
}
</style>

<style>
@import '~/style/weather-icons/css/weather-icons-meteostat.css';
@import '~/style/weather-icons/css/weather-icons-wind-meteostat.css';
</style>
