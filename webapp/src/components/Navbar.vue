<template>
  <div>
    <!-- Navbar -->
    <nav class="navbar navbar-expand-lg main-navbar">
      <div class="container-fluid">
        <router-link class="navbar-brand" :to="$lp('/')">
          <img src="/assets/images/logo.svg" class="logo" width="32" height="32" alt="Meteostat">
          <span class="wordmark d-none d-xl-inline" aria-hidden="true">Meteostat</span>
        </router-link>
        <div class="search ms-lg-3">
          <span class="search-icon">
            <span v-if="loadingResults" class="spinner-border spinner-border-sm" role="status" />
            <icon v-else icon="search" />
          </span>
          <input
            id="search"
            ref="search"
            v-model="term"
            type="text"
            class="search-input"
            :placeholder="t('$searchPlaceholder')"
            :aria-label="t('$searchPlaceholder')"
            autocomplete="off"
            @input="debounce(search, 300, 'search')"
            @keydown.enter="openFirst"
            @keydown.esc="clearSearch"
          >
          <kbd class="search-hotkey d-none d-lg-inline">/</kbd>
          <div v-if="results.places || results.stations" ref="results" class="search-results list-group">
            <div v-if="results.places" class="search-category list-group-item fw-bold">
              {{ t('places') }}
            </div>
            <router-link
              v-for="place in results.places"
              :key="place.id"
              class="search-result list-group-item list-group-item-action"
              :to="$lp(`/place/${place.id}`)"
            >
              <img
                :src="flagUrl(place.country)"
                alt=""
                class="country-flag me-2"
              />
              <span class="text-truncate">
                <span>{{ place.name }}</span>
                <small v-if="place.region" class="text-muted">, {{ place.region }}</small>
              </span>
              <span v-if="place.type === 'terrain' && place.elevation != null" class="ms-auto text-nowrap">
                <code class="result-badge result-id"><Icon icon="mountain" class="me-1" />{{ place.elevation }} m</code>
              </span>
            </router-link>
            <div v-if="results.stations" class="search-category list-group-item fw-bold">
              {{ t('stations') }}
            </div>
            <router-link
              v-for="station in results.stations"
              :key="station.id"
              class="search-result list-group-item list-group-item-action"
              :to="$lp(`/station/${station.id}`)"
            >
              <img
                :src="flagUrl(station.country)"
                alt=""
                class="country-flag me-2"
              />
              <span class="text-truncate me-1">
                <span>{{ station.name }}</span>
                <small v-if="station.region" class="text-muted">, {{ station.region }}</small>
              </span>
              <span class="ms-auto text-nowrap">
                <code class="result-badge result-id">{{ station.id }}</code>
              </span>
            </router-link>
          </div>
        </div>
        <button
          class="navbar-toggler"
          type="button"
          data-bs-toggle="collapse"
          data-bs-target="#navbarNav"
          aria-controls="navbarNav"
          aria-expanded="false"
          aria-label="Menu"
        >
          <svg
            viewBox="0 0 24 24"
            width="20"
            height="20"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
          >
            <path d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>
        <div id="navbarNav" ref="navbar-collapse" class="collapse navbar-collapse">
          <ul class="navbar-nav">
            <!-- The home route is the empty child of /:locale, so it would count as active on every app page -->
            <router-link class="nav-item" :to="$lp('/')" active-class="" exact-active-class="router-link-active">
              <span class="nav-link">{{ t('home') }}</span>
            </router-link>
            <router-link class="nav-item" :to="$lp('/maps')">
              <span class="nav-link">{{ t('maps') }}</span>
            </router-link>
            <router-link class="nav-item" :to="$lp('/stations')">
              <span class="nav-link">{{ t('stations') }}</span>
            </router-link>
            <router-link class="nav-item" to="/docs">
              <span class="nav-link">{{ t('documentation') }}</span>
            </router-link>
          </ul>
          <div class="navbar-actions">
            <router-link class="nav-button donate" :class="{ active: $route.name === 'Sponsor' }" :to="$lp('/sponsor')">
              <icon :icon="['fas', 'heart']" />
              {{ t('sponsor') }}
            </router-link>
            <a
              v-if="!englishOnly"
              class="nav-button"
              role="button"
              data-bs-toggle="offcanvas"
              data-bs-target="#settingsSidebar"
              aria-controls="settingsSidebar"
              tabindex="0"
            >
              <icon :icon="['fas', 'cog']" />
              {{ t('settings') }}
            </a>
          </div>
        </div>
      </div>
    </nav>

    <!-- Settings -->
    <div id="settingsSidebar" class="offcanvas offcanvas-end" tabindex="-1">
      <Settings v-if="showSettings" @change="settingsChanged = true" />
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, defineAsyncComponent, computed } from 'vue';
import { useRoute } from 'vue-router';
import { isEnglishOnlyPath } from '~/i18n/path';
import { flagUrl } from '~/utils/flags';
import { fetchJson } from '~/utils/api';
import { useI18n } from 'vue-i18n';
import DebounceMixin from './Debounce.mixin';

/**
 * Async Components
 */
const Settings = defineAsyncComponent(() => import('./Settings.vue'));

export default defineComponent({
  name: 'Navbar',

  components: {
    Settings
  },

  mixins: [DebounceMixin],

  setup(): Record<string, any> {
    const { t } = useI18n();
    const route = useRoute();
    const englishOnly = computed(() => isEnglishOnlyPath(route.path));

    return { t, englishOnly, flagUrl };
  },

  data(): Record<string, any> {
    return {
      term: null,
      loadingResults: false,
      results: {},
      /** Term the results belong to */
      resultsTerm: null,
      showSettings: false,
      settingsChanged: false
    };
  },

  watch: {
    $route(): void {
      this.clearSearch();
    }
  },

  mounted(this: any): void {
    // Close navbar on router navigation
    this.$router.beforeEach(() => {
      const navbar = this.$refs['navbar-collapse'] as HTMLElement;
      const collapse = this.$bs.Collapse.default.getInstance(navbar);
      collapse?.hide();
    });
    // Show settings sidebar
    document.getElementById('settingsSidebar')?.addEventListener('show.bs.offcanvas', () => {
      this.showSettings = true;
    });
    // Reload content after change in settings
    document.getElementById('settingsSidebar')?.addEventListener('hide.bs.offcanvas', () => {
      if (this.settingsChanged) {
        this.$router.go(0);
      }
    });
    // Register search hot key
    document.addEventListener('keydown', (e) => {
      // Not while typing in a field (e.g. "/" in a station name)
      const target = e.target as HTMLElement | null;
      const typing = target?.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target?.tagName ?? '');
      if (e.key === '/' && !typing) {
        e.preventDefault();
        (this.$refs as any).search.focus();
      }
    });
    // Clear search on click
    document.addEventListener('click', (event) =>
      (event?.target as HTMLElement).id === 'search' ? null : this.clearSearch()
    );
    // Handle search results focus
    document.addEventListener('keydown', (e) => {
      if (
        (e.key === 'ArrowDown' || e.key === 'ArrowUp') &&
        ['search-result', 'search-input'].some((r) => document.activeElement?.classList.contains(r))
      ) {
        e.preventDefault();
        const links = this.resultLinks();
        const active = links.indexOf(document.activeElement as HTMLAnchorElement);
        // From the field to the first or last result, and around at both ends
        const next = e.key === 'ArrowDown' ? active + 1 : active < 0 ? links.length - 1 : active - 1;
        links.at(next % links.length)?.focus();
      }
    });
  },

  methods: {
    resultLinks(this: any): HTMLAnchorElement[] {
      return Array.from(this.$refs.results?.getElementsByTagName('a') ?? []);
    },

    async search(this: any): Promise<void> {
      const term = this.term?.trim() ?? '';
      // Results of an earlier term must not replace those of this one
      this.request?.abort();
      clearTimeout(this.debounceTimers.search);
      if (term.length < 3) {
        this.results = {};
        this.resultsTerm = null;
        this.loadingResults = false;
        return;
      }
      const request = (this.request = new AbortController());
      this.loadingResults = true;
      let results = {};
      let resultsTerm = null;
      try {
        const { data } = await fetchJson(`${this.$api}/app/search?q=${encodeURIComponent(term)}&lang=${this.$locale}`, {
          timeout: 10_000,
          signal: request.signal
        });
        // Empty lists: hide the category headers
        const { places, stations } = data;
        results = {
          places: places?.length ? places : undefined,
          stations: stations?.length ? stations : undefined
        };
        resultsTerm = term;
      } catch {
        // Keep the search usable: no results, the user can type again
      }
      if (request.signal.aborted) return;
      this.results = results;
      this.resultsTerm = resultsTerm;
      this.loadingResults = false;
      window._paq?.push(['trackSiteSearch', term, false, false]);
    },

    /** Enter: open the first result, which may have to be loaded before */
    async openFirst(this: any, event: KeyboardEvent): Promise<void> {
      // Confirms a suggestion of an input method, e.g. for Japanese (229: in Safari)
      if (event.isComposing || event.keyCode === 229) return;
      const term = this.term?.trim();
      if (term !== this.resultsTerm) {
        await this.search();
        await this.$nextTick();
      }
      // Not if the visitor typed on or another search started in the meantime
      if (term && term === this.term?.trim() && term === this.resultsTerm) this.resultLinks()[0]?.click();
    },

    clearSearch(this: any): void {
      this.term = null;
      this.search();
    }
  }
});
</script>

<style lang="scss" scoped>
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

$navbar-height: 60px;

.main-navbar {
  min-height: $navbar-height;
  padding: 0;
  border-bottom: 1px solid var(--ms-border);
  background: #fff;

  > .container-fluid {
    min-height: $navbar-height;
    // The first row keeps its place when the mobile menu wraps below it
    align-content: flex-start;

    @include media-breakpoint-up(lg) {
      align-items: stretch;
    }
  }
}

/* Brand */
.navbar-brand {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  height: $navbar-height;
  margin-right: 0;
  padding: 0;

  .wordmark {
    color: var(--ms-ink);
    font-size: 1.25rem;
    font-weight: 700;
    letter-spacing: -0.02em;
  }
}

/* Search */
.search {
  position: relative;
  display: flex;
  flex: 1;
  align-items: center;
  align-self: center;
  // The input's default width, which depends on the font, must not push the menu button to a new line
  min-width: 0;
  max-width: 420px;
  height: 40px;
  margin-left: 0.75rem;
  border: 1px solid var(--ms-border);
  border-radius: 10px;
  background: var(--ms-surface);
  transition:
    border-color 0.15s,
    background 0.15s,
    box-shadow 0.15s;

  @include media-breakpoint-down(lg) {
    position: static;
  }

  @include media-breakpoint-up(sm) {
    min-width: 300px;
  }

  // Fixed width on desktop, so the links don't shift between pages with and without "Settings";
  // it only shrinks where long labels need the space
  @include media-breakpoint-up(lg) {
    flex: 0 1 340px;
    min-width: 150px;
  }

  @include media-breakpoint-up(xl) {
    flex-basis: 400px;
  }

  &:hover {
    border-color: var(--ms-border-strong);
  }

  &:focus-within {
    border-color: rgba(var(--ms-primary-rgb), 0.55);
    background: #fff;
    box-shadow: 0 0 0 4px rgba(var(--ms-primary-rgb), 0.12);
  }

  .search-icon {
    display: grid;
    flex-shrink: 0;
    place-items: center;
    width: 38px;
    color: var(--ms-subtle);
    font-size: 0.9rem;

    .spinner-border {
      width: 0.9rem;
      height: 0.9rem;
      border-width: 0.15em;
    }
  }

  .search-input {
    flex: 1;
    min-width: 0;
    height: 100%;
    padding: 0 0.75rem 0 0;
    border: 0;
    outline: 0;
    background: transparent;
    color: var(--ms-ink);
    // Keep at >= 16px: iOS browsers auto-zoom on focus for smaller inputs
    font-size: 1rem;

    &::placeholder {
      color: var(--ms-subtle);
    }
  }

  .search-hotkey {
    margin-right: 0.5rem;
    padding: 0.1rem 0.45rem;
    border: 1px solid var(--ms-border);
    border-radius: 5px;
    background: #fff;
    color: var(--ms-muted);
    font-family: inherit;
    font-size: 0.7rem;
    box-shadow: none;
  }

  &:focus-within .search-hotkey {
    display: none !important;
  }
}

/* Search results */
.search-results {
  position: absolute;
  top: calc(100% + 6px);
  left: 0;
  z-index: 9999;
  width: 100%;
  overflow: hidden;
  padding: 0.35rem;
  border: 1px solid var(--ms-border);
  border-radius: 12px;
  background: #fff;
  box-shadow:
    0 12px 32px -8px rgba(15, 27, 45, 0.18),
    0 4px 8px -4px rgba(15, 27, 45, 0.08);

  @include media-breakpoint-down(lg) {
    top: $navbar-height - 4px;
    left: 0.75rem;
    width: calc(100% - 1.5rem);
  }

  .list-group-item {
    border: 0;
  }

  .search-category {
    padding: 0.6rem 0.65rem 0.3rem;
    background: transparent;
    color: var(--ms-subtle);
    font-size: 0.7rem;
    font-weight: 600 !important;
    letter-spacing: 0.06em;
    text-transform: uppercase;
  }

  .search-result {
    display: flex;
    align-items: center;
    width: 100%;
    padding: 0.5rem 0.65rem;
    border-radius: 8px;
    color: var(--ms-text);
    font-size: 0.925rem;

    &:hover,
    &:focus {
      background: var(--ms-surface-2);
      color: var(--ms-ink);
      outline: 0;
    }

    .country-flag {
      flex-shrink: 0;
      width: 18px;
      height: 13.5px;
      border-radius: 2px;
      box-shadow: 0 0 0 1px rgb(0 0 0 / 8%);
      object-fit: cover;
    }

    small {
      color: var(--ms-subtle) !important;
    }
  }

  .result-badge {
    display: inline-block;
    padding: 0.15rem 0.4rem;
    border-radius: 5px;
    background: var(--ms-surface-2);
    color: var(--ms-muted);
    font-size: 0.7rem;
    font-weight: 600;
    vertical-align: middle;
  }

  .result-id {
    border: 1px solid var(--ms-border);
    background: #fff;
    color: var(--ms-text);
    font-family: var(--ms-mono);
    font-weight: 500;
  }
}

/* Mobile menu toggle */
.navbar-toggler {
  display: grid;
  place-items: center;
  width: 40px;
  height: 40px;
  margin-left: 0.5rem;
  padding: 0;
  border: 0;
  border-radius: 8px;
  color: var(--ms-text);

  &:hover {
    background: var(--ms-surface-2);
  }

  &:focus {
    box-shadow: none;
  }
}

/* Links */
.navbar-collapse {
  @include media-breakpoint-up(lg) {
    flex-shrink: 0;
    align-items: stretch;
    margin-left: 1.25rem;
  }

  @include media-breakpoint-down(lg) {
    margin: 0 -0.75rem;
    padding: 0.5rem 0.75rem 1rem;
    border-top: 1px solid var(--ms-border);
  }
}

.navbar-nav {
  gap: 0.25rem;

  .nav-item {
    position: relative;
    display: flex;
    align-items: center;
    text-decoration: none;
  }

  .nav-link {
    padding: 0.5rem 0.7rem;
    color: var(--ms-muted);
    font-size: 0.925rem;
    font-weight: 500;
    white-space: nowrap;
    transition: color 0.15s;
  }

  .nav-item:hover .nav-link {
    color: var(--ms-ink);
  }

  .nav-item.router-link-active .nav-link {
    color: $primary;
  }

  // Active underline on the navbar's bottom edge (same as the section bars)
  @include media-breakpoint-up(lg) {
    .nav-item.router-link-active::after {
      content: '';
      position: absolute;
      right: 0.7rem;
      bottom: -1px;
      left: 0.7rem;
      height: 2px;
      border-radius: 2px;
      background: $primary;
    }
  }

  @include media-breakpoint-down(lg) {
    gap: 0;

    .nav-link {
      padding: 0.6rem 0.25rem;
    }
  }
}

/* Donate & settings */
.navbar-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-left: auto;

  @include media-breakpoint-down(lg) {
    margin-top: 0.5rem;

    .nav-button {
      flex: 1;
      justify-content: center;
    }
  }
}

.nav-button {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  height: 38px;
  padding: 0 0.9rem;
  border: 1px solid var(--ms-border);
  border-radius: 10px;
  background: #fff;
  color: var(--ms-text);
  font-size: 0.9rem;
  font-weight: 500;
  text-decoration: none;
  white-space: nowrap;
  cursor: pointer;
  transition:
    border-color 0.15s,
    background 0.15s,
    color 0.15s;

  svg {
    color: var(--ms-subtle);
    transition: color 0.15s;
  }

  &:hover {
    border-color: var(--ms-border-strong);
    background: var(--ms-surface);
    color: var(--ms-ink);
  }

  &.donate svg {
    color: $danger;
  }

  &.donate:hover {
    border-color: rgba($danger, 0.35);
    background: rgba($danger, 0.05);
  }

  &.donate.active {
    border-color: $danger;
    background: $danger;
    color: #fff;

    svg {
      color: #fff;
    }
  }
}
</style>

<i18n>
{
  "en": {
    "$searchPlaceholder": "Station or Place",
    "places": "Places",
    "stations": "Stations"
  },
  "de": {
    "$searchPlaceholder": "Wetterstation oder Ort",
    "places": "Orte",
    "stations": "Stationen"
  },
  "it": {
    "$searchPlaceholder": "Stazione o luogo",
    "places": "Luoghi",
    "stations": "Stazioni"
  },
  "es": {
    "$searchPlaceholder": "Estación o lugar",
    "places": "Lugares",
    "stations": "Estaciones"
  },
  "nl": {
    "$searchPlaceholder": "Station of plaats",
    "places": "Plaatsen",
    "stations": "Stations"
  },
  "fr": {
    "$searchPlaceholder": "Station ou lieu",
    "places": "Lieux",
    "stations": "Stations"
  },
  "pt": {
    "$searchPlaceholder": "Estação ou local",
    "places": "Locais",
    "stations": "Estações"
  },
  "ru": {
    "$searchPlaceholder": "Станция или место",
    "places": "Места",
    "stations": "Станции"
  }
}
</i18n>
