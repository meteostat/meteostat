<template>
  <!-- Over the whole page; in fullscreen inside the map (only its element is shown) -->
  <Teleport
    to="body"
    :disabled="inline"
  >
    <div
      :id="id"
      ref="panel"
      class="offcanvas offcanvas-end show map-list"
      role="dialog"
      :aria-labelledby="`${id}-title`"
      tabindex="-1"
      @keydown.esc="$emit('close')"
    >
      <div class="offcanvas-header">
        <div class="map-list-heading">
          <h5
            :id="`${id}-title`"
            class="offcanvas-title"
          >
            {{ labels.title }}
          </h5>
          <span class="map-list-count">{{ labels.count(found.length) }}</span>
        </div>
        <button
          type="button"
          class="btn-close"
          :aria-label="labels.close"
          @click="$emit('close')"
        />
      </div>

      <div
        class="map-list-search"
        role="search"
      >
        <icon
          :icon="['fas', 'search']"
          class="map-list-search-icon"
          aria-hidden="true"
        />
        <input
          v-model="query"
          type="search"
          class="form-control form-control-sm"
          :placeholder="labels.search"
          :aria-label="labels.search"
          autocomplete="off"
          spellcheck="false"
          @keydown.esc.stop="onSearchEscape"
        >
      </div>

      <div
        ref="scroll"
        class="offcanvas-body map-list-scroll"
      >
        <table
          v-if="found.length"
          class="map-list-table"
        >
          <thead>
            <tr>
              <th
                v-for="column in columns"
                :key="column.key"
                scope="col"
                :class="`map-list-col-${column.key}`"
                :aria-sort="sort.key === column.key ? (sort.direction === 'asc' ? 'ascending' : 'descending') : undefined"
              >
                <button
                  type="button"
                  class="map-list-sort"
                  :class="{ active: sort.key === column.key }"
                  :title="column.title"
                  @click="sort = nextSort(sort, column.key)"
                >
                  <span>{{ column.label }}</span>
                  <icon
                    v-if="sort.key === column.key"
                    :icon="['fas', sort.direction === 'asc' ? 'arrow-up' : 'arrow-down']"
                    class="map-list-arrow"
                  />
                </button>
              </th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="point in shown"
              :key="point.station.id"
              :class="{ selected: point.station.id === selected }"
              @click="$emit('select', point.station)"
              @mouseenter="$emit('hover', point.station)"
              @mouseleave="$emit('hover', null)"
            >
              <td class="map-list-col-name">
                <div class="map-list-station">
                  <img
                    :src="flagUrl(point.station.country)"
                    class="map-list-flag"
                    :alt="point.station.country"
                    :title="point.station.country"
                    width="16"
                    height="12"
                    loading="lazy"
                  >
                  <!-- Keyboard access to the row -->
                  <button
                    type="button"
                    class="map-list-name"
                    :title="point.station.name"
                    :aria-pressed="point.station.id === selected"
                    @click.stop="$emit('select', point.station)"
                    @focus="$emit('hover', point.station)"
                    @blur="$emit('hover', null)"
                  >
                    {{ point.station.name }}
                  </button>
                </div>
              </td>
              <td class="map-list-col-elevation">
                <template v-if="point.station.elevation !== null">
                  {{ point.station.elevation.toLocaleString(locale) }}
                </template>
              </td>
              <td class="map-list-col-value">
                <span
                  v-if="!parameter.categorical"
                  class="map-list-swatch"
                  :style="{ background: colorOf(parameter, point.value) }"
                  aria-hidden="true"
                />
                {{ formatPoint(point) }}
              </td>
            </tr>
          </tbody>
        </table>
        <p
          v-else
          class="map-list-empty"
        >
          {{ query.trim() && points.length ? labels.noMatch : labels.empty }}
        </p>
        <button
          v-if="shown.length < sorted.length"
          type="button"
          class="btn btn-sm btn-outline-secondary map-list-more"
          @click="limit += PAGE"
        >
          {{ labels.more }}
        </button>
      </div>
    </div>
  </Teleport>
</template>

<script lang="ts">
import { defineComponent, markRaw, type PropType } from 'vue';
import { flagUrl } from '~/utils/flags';
import type { MapPoint } from './observations';
import { colorOf, formatValue, type MapParameter, type UnitSystem } from './parameters';
import { DEFAULT_SORT, nextSort, searchPoints, sortPoints, type StationSort, type StationSortKey } from './stationList';

export interface MapStationListLabels {
  title: string;
  close: string;
  /** e.g. "1,234 stations" */
  count: (count: number) => string;
  station: string;
  elevation: string;
  /** Tooltip of the elevation header, with its unit */
  elevationTitle: string;
  /** Header of the value column (parameter and unit) and its tooltip */
  value: string;
  valueTitle: string;
  more: string;
  empty: string;
  /** Placeholder of the search field */
  search: string;
  /** No station matches the search */
  noMatch: string;
}

/** Rows rendered at first and added by "Show more": a world view has thousands of stations */
const PAGE = 100;

/** Offcanvas (right) listing the stations in the current map view, sortable by name, elevation and value */
export default defineComponent({
  name: 'MapStationList',

  props: {
    /** ID of the panel (for the button's aria-controls) */
    id: {
      type: String,
      required: true
    },
    /** Move the focus to the panel when it opens */
    autofocus: {
      type: Boolean,
      default: true
    },
    /** Render in place instead of in <body> (the map is fullscreen) */
    inline: {
      type: Boolean,
      default: false
    },
    /** Stations in view with a value of the parameter */
    points: {
      type: Array as PropType<MapPoint[]>,
      required: true
    },
    parameter: {
      type: Object as PropType<MapParameter>,
      required: true
    },
    units: {
      type: String as PropType<UnitSystem>,
      default: 'metric'
    },
    locale: {
      type: String,
      default: 'en'
    },
    /** Values with the decimals of the station details (the parameter's detailDigits) */
    decimals: {
      type: Boolean,
      default: false
    },
    /** ID of the selected station */
    selected: {
      type: String as PropType<string | null>,
      default: null
    },
    labels: {
      type: Object as PropType<MapStationListLabels>,
      required: true
    },
    /** Name of a weather condition code (categorical parameter) */
    conditionName: {
      type: Function as PropType<(code: number) => string>,
      default: (code: number) => String(code)
    }
  },

  /** hover: station pointed at or focused in the list, null when it's left */
  emits: ['select', 'close', 'hover'],

  setup() {
    return { flagUrl, colorOf, nextSort, PAGE };
  },

  data() {
    return {
      sort: { ...DEFAULT_SORT } as StationSort,
      limit: PAGE,
      /** Filter by station name */
      query: ''
    };
  },

  computed: {
    /** Stations matching the search */
    found(): MapPoint[] {
      return searchPoints(this.points, this.query);
    },

    sorted(): MapPoint[] {
      // Thousands of objects: don't make them reactive
      return markRaw(sortPoints(this.found, this.sort, this.locale));
    },

    shown(): MapPoint[] {
      return this.sorted.slice(0, this.limit);
    },

    columns(): Array<{ key: StationSortKey; label: string; title: string }> {
      return [
        { key: 'name', label: this.labels.station, title: this.labels.station },
        { key: 'elevation', label: this.labels.elevation, title: this.labels.elevationTitle },
        { key: 'value', label: this.labels.value, title: this.labels.valueTitle }
      ];
    }
  },

  watch: {
    /** Another order: start at the top again */
    query() {
      this.limit = PAGE;
      (this.$refs.scroll as HTMLElement | undefined)?.scrollTo({ top: 0 });
    },

    sort() {
      this.limit = PAGE;
      (this.$refs.scroll as HTMLElement | undefined)?.scrollTo({ top: 0 });
    }
  },

  /** The hovered row may go away (list closed) without a mouseleave */
  beforeUnmount() {
    this.$emit('hover', null);
  },

  mounted() {
    if (this.autofocus) (this.$refs.panel as HTMLElement).focus({ preventScroll: true });
  },

  methods: {
    /** Esc clears the search first, then closes the list */
    onSearchEscape() {
      if (this.query) this.query = '';
      else this.$emit('close');
    },

    /** The panel (the component's root is the teleport) */
    panel(): HTMLElement | undefined {
      return this.$refs.panel as HTMLElement | undefined;
    },

    formatPoint({ value }: MapPoint): string {
      if (this.parameter.categorical) return this.conditionName(Math.round(value));
      const digits = this.decimals ? this.parameter.detailDigits?.[this.units] : undefined;
      return formatValue(this.parameter, value, this.units, this.locale, digits);
    }
  }
});
</script>

<style lang="scss" scoped>
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

// Bootstrap's offcanvas (global styles, like the settings): no backdrop, so the map stays usable
// and the list follows it. Above the map's controls, also in fullscreen.
.map-list {
  z-index: 1045;

  &:focus {
    outline: none;
  }
}

.map-list-heading {
  min-width: 0;
  line-height: 1.2;
}

.map-list-count {
  color: var(--ms-muted);
  font-size: 0.75rem;
}

.map-list-search {
  position: relative;
  flex-shrink: 0;
  padding: 0.6rem 1.25rem;
  border-bottom: 1px solid var(--ms-border);

  .form-control {
    padding-left: 2rem;
    border-color: var(--ms-border-strong);
    border-radius: 8px;
    font-size: 0.85rem;

    &:focus {
      border-color: var(--ms-primary);
      box-shadow: 0 0 0 3px rgba(var(--ms-primary-rgb), 0.15);
    }
  }
}

.map-list-search-icon {
  position: absolute;
  top: 50%;
  left: 1.95rem;
  color: var(--ms-subtle);
  font-size: 0.75rem;
  transform: translateY(-50%);
  pointer-events: none;
}

.map-list-scroll {
  padding: 0;
  overscroll-behavior: contain;
}

.map-list-table {
  width: 100%;
  table-layout: fixed;
  border-collapse: collapse;
  font-size: 0.82rem;

  th {
    position: sticky;
    top: 0;
    z-index: 1;
    padding: 0;
    border-bottom: 1px solid var(--ms-border);
    background: var(--ms-surface);
  }

  td {
    padding: 0.3rem 0.5rem;
    border-bottom: 1px solid var(--ms-border);
    color: var(--ms-ink);
    white-space: nowrap;
  }

  // In line with the header
  td:first-child,
  th:first-child .map-list-sort {
    padding-left: 1.25rem;
  }

  td:last-child,
  th:last-child .map-list-sort {
    padding-right: 1.25rem;
  }

  tbody tr {
    cursor: pointer;

    &:hover {
      background: var(--ms-surface);
    }

    &.selected {
      background: rgba(var(--ms-primary-rgb), 0.08);
      box-shadow: inset 3px 0 0 var(--ms-primary);
    }
  }
}

.map-list-station {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  min-width: 0;
}

.map-list-col-elevation {
  width: 5.75rem;
  color: var(--ms-muted) !important;
  font-variant-numeric: tabular-nums;
  text-align: right;
}

.map-list-col-value {
  width: 7.25rem;
  font-variant-numeric: tabular-nums;
  font-weight: 600;
  text-align: right;
  // Weather condition names
  overflow: hidden;
  text-overflow: ellipsis;
}

.map-list-sort {
  display: flex;
  align-items: center;
  gap: 0.3rem;
  width: 100%;
  padding: 0.4rem 0.5rem;
  border: 0;
  background: none;
  color: var(--ms-muted);
  font-size: 0.75rem;
  font-weight: 600;
  white-space: nowrap;

  span {
    overflow: hidden;
    text-overflow: ellipsis;
  }

  &.active {
    color: var(--ms-ink);
  }

  &:hover {
    color: var(--ms-ink);
  }

  &:focus-visible {
    outline: 2px solid var(--ms-primary);
    outline-offset: -2px;
  }

  // Numbers: right-aligned like their values
  .map-list-col-elevation &,
  .map-list-col-value & {
    justify-content: flex-end;
  }
}

.map-list-arrow {
  flex-shrink: 0;
  font-size: 0.65rem;
}

.map-list-flag {
  flex-shrink: 0;
  border-radius: 2px;
  box-shadow: 0 0 0 1px rgb(0 0 0 / 8%);
  object-fit: cover;
}

.map-list-name {
  min-width: 0;
  overflow: hidden;
  padding: 0;
  border: 0;
  background: none;
  color: inherit;
  text-align: left;
  text-overflow: ellipsis;
  white-space: nowrap;

  &:focus-visible {
    outline: 2px solid var(--ms-primary);
    outline-offset: 1px;
  }
}

.map-list-swatch {
  display: inline-block;
  width: 0.55rem;
  height: 0.55rem;
  margin-right: 0.3rem;
  border-radius: 50%;
  box-shadow: 0 0 0 1px rgb(0 0 0 / 10%);
  vertical-align: 0.05rem;
}

.map-list-more {
  display: block;
  margin: 0.6rem auto;
}

.map-list-empty {
  margin: 1rem 0.9rem;
  color: var(--ms-muted);
  font-size: 0.85rem;
}
</style>
