<template>
  <div class="home">
    <!-- Hero -->
    <section class="home-hero">
      <div class="home-hero-inner">
        <div class="home-hero-copy">
          <span class="home-eyebrow">{{ t('eyebrow') }}</span>
          <h1>{{ t('$slogan') }}</h1>
          <p class="home-lead">{{ t('$heroText') }}</p>
          <div class="home-actions">
            <button type="button" class="btn btn-primary home-btn" @click="myLocation()">
              <icon :icon="['fas', 'map-marker-alt']" />
              {{ t('myLocation') }}
            </button>
            <button type="button" class="btn btn-light home-btn" @click="findStations()">
              <icon :icon="['fas', 'search']" />
              {{ t('findStations') }}
            </button>
          </div>
          <div v-if="goldSponsors.length" class="home-sponsors">
            <span class="home-sponsors-label">{{ t('sponsoredBy') }}</span>
            <sponsor-logos :sponsors="goldSponsors" :size="24" />
          </div>
        </div>
        <div class="home-hero-visual">
          <HeroStripes />
        </div>
      </div>
    </section>

    <!-- What you get -->
    <section class="home-section">
      <div class="home-features">
        <div v-for="(feature, i) in features" :key="i" class="home-feature">
          <span class="home-feature-icon" :style="{ '--tint': feature.tint }" v-html="feature.icon" />
          <h2>{{ t(`$features[${i}].title`) }}</h2>
          <p>{{ t(`$features[${i}].text`) }}</p>
        </div>
      </div>
      <research-marquee class="home-research" />
    </section>

    <!-- Weather maps -->
    <section class="home-section">
      <div class="home-card home-maps">
        <div class="home-maps-copy">
          <span class="home-eyebrow">{{ t('mapsEyebrow') }}</span>
          <h2>{{ t('mapsTitle') }}</h2>
          <p>{{ t('mapsText') }}</p>
          <div class="home-maps-modes">
            <router-link
              v-for="item in mapModes"
              :key="item.id"
              :to="{ path: $lp('/maps'), query: item.query }"
              class="home-maps-mode"
            >
              <icon :icon="['fas', item.icon]" class="home-maps-mode-icon" />
              <span class="home-maps-mode-text">
                <strong>{{ t(`mapModes.${item.id}.label`) }}</strong>
                <small>{{ t(`mapModes.${item.id}.text`, { period }) }}</small>
              </span>
            </router-link>
          </div>
        </div>
        <!-- Decorative: station markers colored by temperature -->
        <router-link :to="$lp('/maps')" class="home-maps-preview" tabindex="-1" aria-hidden="true">
          <span
            v-for="(marker, i) in previewMarkers"
            :key="i"
            :class="marker.cluster ? 'home-maps-cluster' : 'home-maps-station'"
            :style="{ left: `${marker.x}%`, top: `${marker.y}%`, background: marker.color, color: marker.text }"
          >
            {{ marker.value }}
          </span>
        </router-link>
      </div>
    </section>

    <!-- MCP server -->
    <section class="home-section">
      <div class="home-card home-mcp">
        <div>
          <span class="home-eyebrow">
            {{ t('mcpEyebrow') }}
            <span class="home-mcp-beta">Beta</span>
          </span>
          <h2>{{ t('mcpTitle') }}</h2>
          <p>{{ t('mcpText') }}</p>
        </div>
        <div class="home-mcp-connect">
          <copy-input>
            <div class="form-floating">
              <input id="mcp-url" type="text" class="form-control bg-white" :value="mcpUrl" readonly />
              <label for="mcp-url">{{ t('mcpUrl') }}</label>
            </div>
          </copy-input>
          <div class="home-actions">
            <router-link class="btn btn-primary home-btn" to="/docs/mcp">
              <icon :icon="['fas', 'arrow-right']" />
              {{ t('mcpDocs') }}
            </router-link>
          </div>
        </div>
      </div>
    </section>

    <!-- Community and developers -->
    <section class="home-section home-cards">
      <div class="home-card">
        <img src="/assets/images/illustration-community.svg" class="home-card-art" width="700" height="350" alt="" loading="lazy" />
        <span class="home-eyebrow">{{ t('supportEyebrow') }}</span>
        <h2>{{ t('$sections[0].title') }}</h2>
        <p>{{ t('$sections[0].text') }}</p>
        <div class="home-actions">
          <router-link class="btn btn-light home-btn" :to="$lp('/sponsor')">
            <icon :icon="['fas', 'heart']" class="text-danger" />
            {{ t('becomeSponsor') }}
          </router-link>
        </div>
      </div>
      <div class="home-card">
        <span class="home-eyebrow">{{ t('developersEyebrow') }}</span>
        <h2>{{ t('$sections[1].title') }}</h2>
        <p>{{ t('$sections[1].text') }}</p>
        <div class="home-dev-links">
          <router-link v-for="link in devLinks" :key="link.to" :to="link.to" class="home-dev-link">
            <span>{{ t(link.label) }}</span>
            <icon :icon="['fas', 'arrow-right']" />
          </router-link>
        </div>
        <div class="home-actions">
          <router-link class="btn btn-primary home-btn" to="/docs">
            <icon :icon="['fas', 'code']" />
            {{ t('documentation') }}
          </router-link>
          <a class="btn btn-light home-btn" href="https://github.com/meteostat" target="_blank" rel="noreferrer">
            <icon :icon="['fab', 'github']" />
            GitHub
          </a>
        </div>
      </div>
    </section>
  </div>
</template>

<script lang="ts">
import { defineComponent } from 'vue';
import { useI18n } from 'vue-i18n';
import { encodePlacemark } from '~/utils/placemarks';
import { fetchJson } from '~/utils/api';
import CopyInput from '~/components/CopyInput.vue';
import HeroStripes from '~/components/home/HeroStripes.vue';
import ResearchMarquee from '~/components/ResearchMarquee.vue';
import SponsorLogos from '~/components/SponsorLogos.vue';
import { sponsorGroups } from '~/sponsors/data';
import { MAP_MODES, colorOf, findParameter, textColorOn } from '~/components/maps/parameters';
import { periodLabel, referencePeriod } from '~/components/maps/normals';

const icon = (d: string) =>
  `<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;

/** "What you get" tiles; texts in the i18n block ($features) */
const FEATURES = [
  {
    tint: '#0678be',
    icon: icon('<path d="M12 21s-6-5.3-6-10a6 6 0 0 1 12 0c0 4.7-6 10-6 10z"/><circle cx="12" cy="11" r="2.2"/>')
  },
  { tint: '#c2410c', icon: icon('<path d="M14 14.8V5a2 2 0 0 0-4 0v9.8a4 4 0 1 0 4 0z"/><path d="M12 9v6"/>') },
  { tint: '#0f8a5f', icon: icon('<path d="M4 19h16"/><path d="M6 15l4-5 3 3 5-7"/>') },
  {
    tint: '#7c4dcc',
    icon: icon('<rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 7.5-2"/>')
  }
];

/** Entry points into the docs (developers card) */
const DEV_LINKS = [
  { label: 'python', to: '/docs/python' },
  { label: 'cli', to: '/docs/cli' },
  { label: 'api', to: '/docs/api' },
  { label: 'datasets', to: '/docs/data' }
];

/** Public MCP server for AI agents (MCP card) */
const MCP_URL = 'https://api.meteostat.net/mcp';

/** Map datasets (weather maps card): the live map has no mode in its URL */
const MAP_LINKS = MAP_MODES.filter((mode) => mode.available).map(({ id, icon }) => ({
  id,
  icon,
  query: id === 'observations' ? {} : { mode: id }
}));

/** Preview of the weather maps card: station markers (x, y in %) and clusters with temperatures */
const PREVIEW = [
  { x: 14, y: 18, value: 11, cluster: true },
  { x: 36, y: 12, value: 14 },
  { x: 58, y: 22, value: 16, cluster: true },
  { x: 82, y: 14, value: 9 },
  { x: 24, y: 42, value: 17 },
  { x: 46, y: 38, value: 19, cluster: true },
  { x: 70, y: 46, value: 18 },
  { x: 90, y: 36, value: 13, cluster: true },
  { x: 12, y: 68, value: 22, cluster: true },
  { x: 34, y: 64, value: 24 },
  { x: 56, y: 70, value: 27, cluster: true },
  { x: 78, y: 66, value: 25 },
  { x: 28, y: 88, value: 29 },
  { x: 66, y: 90, value: 31, cluster: true },
  { x: 88, y: 84, value: 33 }
];

const temperature = findParameter('temp')!;

export default defineComponent({
  name: 'Home',

  components: { CopyInput, HeroStripes, ResearchMarquee, SponsorLogos },

  setup(): Record<string, any> {
    const { t } = useI18n();

    const previewMarkers = PREVIEW.map((marker) => {
      const color = colorOf(temperature, marker.value);
      return { ...marker, color, text: textColorOn(color) };
    });

    return {
      t,
      features: FEATURES,
      devLinks: DEV_LINKS,
      mcpUrl: MCP_URL,
      mapModes: MAP_LINKS,
      period: periodLabel(referencePeriod()),
      previewMarkers,
      goldSponsors: sponsorGroups.gold
    };
  },

  methods: {
    async myLocation() {
      if (navigator.geolocation) {
        this.$loading('myLocation');
        navigator.geolocation.getCurrentPosition(
          async (position) => {
            const placemark = encodePlacemark(position.coords.latitude, position.coords.longitude);
            try {
              const place = (await fetchJson(`${this.$api}/app/place?placemark=${placemark}`)).data;
              this.$router.push(this.$lp(`/place/${place.country.toLowerCase()}/${place.id}`));
            } catch {
              // Lookup failed: fall back to the search
              this.findStations();
            } finally {
              this.$loaded('myLocation');
            }
          },
          // Permission denied, position unavailable or timed out: let the user search instead
          () => {
            this.$loaded('myLocation');
            this.findStations();
          },
          { timeout: 15_000, maximumAge: 600_000 }
        );
      }
    },

    findStations() {
      document.getElementById('search')?.focus();
    }
  }
});
</script>

<style lang="scss">
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

.home {
  h1,
  h2 {
    color: var(--ms-ink);
    font-weight: 700;
    letter-spacing: -0.02em;
  }
}

.home-eyebrow {
  display: inline-block;
  margin-bottom: 0.75rem;
  color: var(--ms-primary);
  font-size: 0.8rem;
  font-weight: 650;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.home-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
}

.home-btn {
  display: inline-flex;
  gap: 0.5rem;
  align-items: center;
  justify-content: center;
  height: 44px;
  padding: 0 1.1rem;
  border-radius: 10px;
  font-size: 0.95rem;
  font-weight: 600;

  @include media-breakpoint-down(sm) {
    flex: 1 1 100%;
  }
}

/* Hero ---------------------------------------------------------------------- */
.home-hero {
  position: relative;
  overflow: hidden;
  border-bottom: 1px solid var(--ms-border);
  background:
    radial-gradient(1000px 420px at 85% -10%, rgba($primary, 0.13), transparent 60%),
    radial-gradient(700px 360px at -10% 110%, rgba(#7c4dcc, 0.07), transparent 60%),
    linear-gradient(180deg, #f7fafd, #fff);

  &::before {
    content: '';
    position: absolute;
    inset: 0;
    background: radial-gradient(circle at 1px 1px, rgba(15, 27, 45, 0.08) 1px, transparent 0) 0 0 / 22px 22px;
    mask-image: linear-gradient(180deg, rgba(0, 0, 0, 0.7), transparent 85%);
    pointer-events: none;
  }

  &-inner {
    position: relative;
    display: grid;
    gap: 2.5rem;
    align-items: center;
    max-width: 1200px;
    margin: 0 auto;
    padding: 3rem 1.25rem 3.5rem;

    @include media-breakpoint-up(lg) {
      grid-template-columns: 1fr 1.05fr;
      gap: 3.5rem;
      padding: 5rem 2rem 5.5rem;
    }
  }

  h1 {
    margin-bottom: 1rem;
    font-size: clamp(2rem, 5vw, 3.1rem);
    line-height: 1.1;
  }

  .home-lead {
    max-width: 34rem;
    margin-bottom: 1.75rem;
    color: var(--ms-text);
    font-size: 1.1rem;
    line-height: 1.65;
  }
}

/* Sections ------------------------------------------------------------------ */
.home-section {
  max-width: 1200px;
  margin: 0 auto;
  padding: 3rem 1.25rem 0;

  @include media-breakpoint-up(lg) {
    padding: 4rem 2rem 0;
  }

  &:last-child {
    padding-bottom: 4rem;
  }
}

.home-research {
  margin-top: 2.5rem;
}

.home-features {
  display: grid;
  gap: 1rem;

  // 2 × 2 on tablets, one row on desktops (never 3 + 1)
  @include media-breakpoint-up(sm) {
    grid-template-columns: 1fr 1fr;
  }

  @include media-breakpoint-up(lg) {
    grid-template-columns: repeat(4, 1fr);
  }
}

.home-feature {
  padding: 1.25rem;
  border: 1px solid var(--ms-border);
  border-radius: 12px;
  background: #fff;

  // Phones: icon beside the text keeps the four tiles short
  @include media-breakpoint-down(sm) {
    display: grid;
    grid-template-columns: auto 1fr;
    column-gap: 0.9rem;
    padding: 1rem;

    .home-feature-icon {
      grid-row: span 2;
    }

    h2 {
      margin-top: 0;
    }
  }

  h2 {
    margin: 0.9rem 0 0.35rem;
    font-size: 1.05rem;
  }

  p {
    margin: 0;
    color: var(--ms-muted);
    font-size: 0.9rem;
    line-height: 1.55;
  }

  &-icon {
    display: grid;
    place-items: center;
    width: 2.6rem;
    height: 2.6rem;
    border-radius: 10px;
    background: color-mix(in srgb, var(--tint) 10%, transparent);
    color: var(--tint);
  }
}

.home-cards {
  display: grid;
  gap: 1.25rem;

  @include media-breakpoint-up(lg) {
    grid-template-columns: 1fr 1fr;
  }
}

.home-card {
  display: flex;
  flex-direction: column;
  padding: 1.75rem;
  border: 1px solid var(--ms-border);
  border-radius: 16px;
  background: var(--ms-surface);

  @include media-breakpoint-up(md) {
    padding: 2.25rem;
  }

  h2 {
    margin-bottom: 0.75rem;
    font-size: 1.6rem;
  }

  p {
    margin-bottom: 1.5rem;
    color: var(--ms-text);
    line-height: 1.65;
  }

  .home-actions {
    margin-top: auto;
  }

  &-art {
    width: 100%;
    max-width: 280px;
    height: auto;
    margin-bottom: 1.5rem;
  }
}

.home-sponsors {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 1rem;
  align-items: center;
  margin-top: 2rem;

  &-label {
    color: var(--ms-subtle);
    font-size: 0.75rem;
    font-weight: 650;
    letter-spacing: 0.08em;
    text-transform: uppercase;
  }
}

/* Weather maps -------------------------------------------------------------- */
.home-maps {
  display: grid;
  gap: 2rem;
  align-items: center;

  @include media-breakpoint-up(lg) {
    grid-template-columns: 1.15fr 1fr;
    gap: 3rem;
  }

  p {
    max-width: 38rem;
  }
}

.home-maps-modes {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
  gap: 0.5rem;
}

.home-maps-mode {
  display: flex;
  gap: 0.7rem;
  align-items: center;
  padding: 0.7rem 0.9rem;
  border: 1px solid var(--ms-border);
  border-radius: 10px;
  background: #fff;
  color: var(--ms-ink);
  text-decoration: none;
  transition:
    border-color 0.15s,
    color 0.15s;

  &-icon {
    flex: none;
    width: 1.1rem;
    color: var(--ms-primary);
  }

  &-text {
    display: flex;
    flex-direction: column;
    min-width: 0;
    line-height: 1.3;

    strong {
      font-size: 0.9rem;
      font-weight: 600;
    }

    small {
      color: var(--ms-muted);
      font-size: 0.75rem;
      // Long translations (e.g. "Aktuelle Beobachtungen") on narrow buttons
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  &:hover {
    border-color: rgba(var(--ms-primary-rgb), 0.45);
    color: var(--ms-primary);
  }
}

.home-maps-preview {
  position: relative;
  display: block;
  aspect-ratio: 16 / 10;
  overflow: hidden;
  border: 1px solid var(--ms-border);
  border-radius: 12px;
  background:
    radial-gradient(circle at 1px 1px, rgba(15, 27, 45, 0.1) 1px, transparent 0) 0 0 / 18px 18px,
    radial-gradient(420px 260px at 30% 30%, rgba(#9fc9df, 0.35), transparent 70%),
    linear-gradient(180deg, #eef4f8, #f7f4ee);

  // Phones: the dataset buttons are enough
  @include media-breakpoint-down(md) {
    display: none;
  }
}

.home-maps-station,
.home-maps-cluster {
  position: absolute;
  display: flex;
  align-items: center;
  justify-content: center;
  transform: translate(-50%, -50%);
  font-size: 0.72rem;
  font-variant-numeric: tabular-nums;
  font-weight: 600;
  line-height: 1;
}

.home-maps-station {
  min-width: 30px;
  height: 22px;
  padding: 0 6px;
  border: 1px solid rgba(255, 255, 255, 0.95);
  border-radius: 6px;
  box-shadow: 0 1px 4px rgba(15, 27, 45, 0.3);
}

.home-maps-cluster {
  width: 36px;
  height: 36px;
  border: 2px solid rgba(255, 255, 255, 0.95);
  border-radius: 50%;
  box-shadow: 0 2px 6px rgba(15, 27, 45, 0.25);
  font-size: 0.8rem;
}

/* MCP server ---------------------------------------------------------------- */
.home-mcp {
  display: grid;
  gap: 1.5rem;
  align-items: center;

  @include media-breakpoint-up(lg) {
    grid-template-columns: 1.15fr 1fr;
    gap: 3rem;
  }

  p {
    max-width: 38rem;
    margin-bottom: 0;
  }

  &-beta {
    margin-left: 0.35rem;
    padding: 0.15rem 0.5rem;
    border-radius: 999px;
    background: rgba(var(--ms-primary-rgb), 0.12);
    font-size: 0.7rem;
  }

  &-connect {
    display: grid;
    gap: 1rem;
    min-width: 0;
  }
}

.home-dev-links {
  display: grid;
  grid-template-columns: 1fr;
  gap: 0.5rem;
  margin-bottom: 1.5rem;

  @include media-breakpoint-up(sm) {
    grid-template-columns: 1fr 1fr;
  }
}

.home-dev-link {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.7rem 0.9rem;
  border: 1px solid var(--ms-border);
  border-radius: 10px;
  background: #fff;
  color: var(--ms-ink);
  font-size: 0.9rem;
  font-weight: 600;
  text-decoration: none;
  transition:
    border-color 0.15s,
    color 0.15s;

  svg {
    color: var(--ms-subtle);
    font-size: 0.8rem;
    transition: transform 0.15s;
  }

  &:hover {
    border-color: rgba(var(--ms-primary-rgb), 0.45);
    color: var(--ms-primary);

    svg {
      color: var(--ms-primary);
      transform: translateX(2px);
    }
  }
}
</style>

<i18n>
{
  "en": {
    "$slogan": "The Weather's Record Keeper",
    "$heroText": "Weather and climate database providing detailed weather data for thousands of weather stations and places worldwide. Check yesterday's temperatures or discover the weather of centuries ago.",
    "myLocation": "My Location",
    "findStations": "Find Stations",
    "$sections": [
      {
        "title": "Powered by You.",
        "text": "Meteostat provides open weather and climate data for everyone. Become a sponsor and support Meteostat on its mission of democratizing meteorological data. Your sponsorship also supports dozens of educational and research projects that rely on Meteostat data."
      },
      {
        "title": "Made for Developers.",
        "text": "Meteostat is one of the largest providers of open weather and climate data. Access long-term time series of thousands of weather stations and integrate Meteostat data into your products, applications and workflows. Thanks to our open data policy, Meteostat is an ideal data source for research and educational projects."
      }
    ],
    "eyebrow": "Open weather and climate data",
    "$features": [
      {
        "title": "Stations worldwide",
        "text": "Hourly, daily and monthly observations from thousands of weather stations."
      },
      {
        "title": "Climate normals",
        "text": "See how a period compares with the long-term climate of a place."
      },
      {
        "title": "Charts, tables & export",
        "text": "Explore the data interactively and download it for your own analysis."
      },
      {
        "title": "Free and open",
        "text": "Data is published under the Creative Commons CC BY 4.0 license."
      }
    ],
    "supportEyebrow": "Community",
    "developersEyebrow": "Developers",
    "python": "Python library",
    "cli": "Command line",
    "api": "JSON API",
    "datasets": "Datasets",
    "mcpEyebrow": "AI agents",
    "mcpTitle": "Ask Your AI About the Weather.",
    "mcpText": "Connect Claude, ChatGPT, Copilot and other AI agents to Meteostat through our free MCP server. Then simply ask: What was the hottest day in Frankfurt in the 2020s?",
    "mcpUrl": "MCP server URL",
    "mcpDocs": "Set up your agent",
    "mapsEyebrow": "Weather maps",
    "mapsTitle": "Explore the Weather on a Map.",
    "mapsText": "See temperature, precipitation, wind and more from thousands of weather stations at a glance. Step through the latest hours, any day or month, or compare with the long-term climate.",
    "mapModes": {
      "observations": { "label": "Live", "text": "Latest observations" },
      "hourly": { "label": "Hourly", "text": "Hour by hour" },
      "daily": { "label": "Daily", "text": "Day by day" },
      "monthly": { "label": "Monthly", "text": "Since 1900" },
      "normals": { "label": "Normals", "text": "{period}" }
    }
  },
  "de": {
    "$slogan": "Wetterrückblick und Klimadaten",
    "$heroText": "Wetter- und Klimadatenbank mit detaillierten Wetteraufzeichnungen und Klimastatistiken für tausende Wetterstationen und Orte weltweit. Werfen Sie einen Blick auf die gestrigen Temperaturen oder auf das Wetter vor 100 Jahren.",
    "myLocation": "Mein Standort",
    "findStations": "Stationen finden",
    "$sections": [
      {
        "title": "Freie Daten.",
        "text": "Meteostat bietet offene Wetter- und Klimadaten für alle. Werden Sie Förderer und unterstützen Sie Meteostat bei der Mission, meteorologische Daten zu demokratisieren. Ihre Spende unterstützt auch Dutzende Bildungs- und Forschungsprojekte, die auf Meteostat-Daten angewiesen sind."
      },
      {
        "title": "Für Entwickler.",
        "text": "Meteostat ist einer der größten Anbieter offener Wetter- und Klimadaten. Greifen Sie auf langjährige Zeitreihen tausender Wetterstationen zu und integrieren Sie Meteostat-Daten in Ihre Produkte, Anwendungen und Arbeitsabläufe. Dank unserer offenen Datenpolitik ist Meteostat eine ideale Datenquelle für Forschungs- und Bildungsprojekte."
      }
    ],
    "eyebrow": "Offene Wetter- und Klimadaten",
    "$features": [
      {
        "title": "Stationen weltweit",
        "text": "Stündliche, tägliche und monatliche Beobachtungen tausender Wetterstationen."
      },
      {
        "title": "Klimanormale",
        "text": "Vergleichen Sie einen Zeitraum mit dem langjährigen Klima eines Ortes."
      },
      {
        "title": "Diagramme, Tabellen & Export",
        "text": "Erkunden Sie die Daten interaktiv und laden Sie sie für eigene Auswertungen herunter."
      },
      {
        "title": "Frei und offen",
        "text": "Die Daten stehen unter der Lizenz Creative Commons CC BY 4.0."
      }
    ],
    "supportEyebrow": "Community",
    "developersEyebrow": "Entwickler",
    "python": "Python-Bibliothek",
    "cli": "Kommandozeile",
    "api": "JSON-API",
    "datasets": "Datensätze",
    "mcpEyebrow": "KI-Agenten",
    "mcpTitle": "Fragen Sie Ihre KI nach dem Wetter.",
    "mcpText": "Verbinden Sie Claude, ChatGPT, Copilot und andere KI-Agenten über unseren kostenlosen MCP-Server mit Meteostat. Dann fragen Sie einfach: Was war der heißeste Tag in Frankfurt in den 2020er-Jahren?",
    "mcpUrl": "URL des MCP-Servers",
    "mcpDocs": "Agenten einrichten",
    "mapsEyebrow": "Wetterkarten",
    "mapsTitle": "Das Wetter auf der Karte.",
    "mapsText": "Temperatur, Niederschlag, Wind und mehr von tausenden Wetterstationen auf einen Blick. Gehen Sie durch die letzten Stunden, jeden Tag oder Monat, oder vergleichen Sie mit dem langjährigen Klima.",
    "mapModes": {
      "observations": { "label": "Live", "text": "Aktuelle Beobachtungen" },
      "hourly": { "label": "Stündlich", "text": "Stunde für Stunde" },
      "daily": { "label": "Täglich", "text": "Tag für Tag" },
      "monthly": { "label": "Monatlich", "text": "Seit 1900" },
      "normals": { "label": "Normalwerte", "text": "{period}" }
    }
  },
  "it": {
    "$slogan": "L'archivio del meteo",
    "$heroText": "Database meteo e climatico con dati dettagliati per migliaia di stazioni meteo e luoghi in tutto il mondo. Controlla le temperature di ieri o scopri che tempo faceva secoli fa.",
    "myLocation": "La mia posizione",
    "findStations": "Trova stazioni",
    "$sections": [
      {
        "title": "Sostenuto da te.",
        "text": "Meteostat offre dati meteo e climatici aperti a tutti. Diventa un sostenitore e aiuta Meteostat nella sua missione di democratizzare i dati meteorologici. La tua donazione sostiene anche decine di progetti didattici e di ricerca che si basano sui dati di Meteostat."
      },
      {
        "title": "Pensato per gli sviluppatori.",
        "text": "Meteostat è uno dei maggiori fornitori di dati meteo e climatici aperti. Accedi a serie temporali pluriennali di migliaia di stazioni meteo e integra i dati di Meteostat nei tuoi prodotti, applicazioni e flussi di lavoro. Grazie alla nostra politica di dati aperti, Meteostat è una fonte ideale per progetti di ricerca e didattici."
      }
    ],
    "eyebrow": "Dati meteo e climatici aperti",
    "$features": [
      {
        "title": "Stazioni in tutto il mondo",
        "text": "Osservazioni orarie, giornaliere e mensili da migliaia di stazioni meteo."
      },
      {
        "title": "Normali climatiche",
        "text": "Confronta un periodo con il clima di lungo periodo di un luogo."
      },
      {
        "title": "Grafici, tabelle ed esportazione",
        "text": "Esplora i dati in modo interattivo e scaricali per le tue analisi."
      },
      {
        "title": "Liberi e aperti",
        "text": "I dati sono pubblicati con licenza Creative Commons CC BY 4.0."
      }
    ],
    "supportEyebrow": "Community",
    "developersEyebrow": "Sviluppatori",
    "python": "Libreria Python",
    "cli": "Riga di comando",
    "api": "API JSON",
    "datasets": "Dataset",
    "mcpEyebrow": "Agenti IA",
    "mcpTitle": "Chiedi il meteo alla tua IA.",
    "mcpText": "Collega Claude, ChatGPT, Copilot e altri agenti IA a Meteostat tramite il nostro server MCP gratuito. Poi chiedi semplicemente: qual è stato il giorno più caldo a Francoforte negli anni 2020?",
    "mcpUrl": "URL del server MCP",
    "mcpDocs": "Configura il tuo agente",
    "mapsEyebrow": "Mappe meteo",
    "mapsTitle": "Il meteo sulla mappa.",
    "mapsText": "Temperatura, precipitazioni, vento e altro da migliaia di stazioni meteo a colpo d’occhio. Scorri le ultime ore, qualsiasi giorno o mese, o confronta con il clima di lungo periodo.",
    "mapModes": {
      "observations": { "label": "Live", "text": "Ultime osservazioni" },
      "hourly": { "label": "Orario", "text": "Ora per ora" },
      "daily": { "label": "Giornaliero", "text": "Giorno per giorno" },
      "monthly": { "label": "Mensile", "text": "Dal 1900" },
      "normals": { "label": "Normali", "text": "{period}" }
    }
  },
  "es": {
    "$slogan": "El archivo del tiempo",
    "$heroText": "Base de datos meteorológica y climática con datos detallados de miles de estaciones meteorológicas y lugares de todo el mundo. Consulta las temperaturas de ayer o descubre el tiempo de hace siglos.",
    "myLocation": "Mi ubicación",
    "findStations": "Buscar estaciones",
    "$sections": [
      {
        "title": "Impulsado por ti.",
        "text": "Meteostat ofrece datos meteorológicos y climáticos abiertos para todos. Hazte mecenas y apoya a Meteostat en su misión de democratizar los datos meteorológicos. Tu donación también apoya a decenas de proyectos educativos y de investigación que dependen de los datos de Meteostat."
      },
      {
        "title": "Hecho para desarrolladores.",
        "text": "Meteostat es uno de los mayores proveedores de datos meteorológicos y climáticos abiertos. Accede a series temporales de largo plazo de miles de estaciones meteorológicas e integra los datos de Meteostat en tus productos, aplicaciones y flujos de trabajo. Gracias a nuestra política de datos abiertos, Meteostat es una fuente de datos ideal para proyectos de investigación y educativos."
      }
    ],
    "eyebrow": "Datos meteorológicos y climáticos abiertos",
    "$features": [
      {
        "title": "Estaciones en todo el mundo",
        "text": "Observaciones horarias, diarias y mensuales de miles de estaciones meteorológicas."
      },
      {
        "title": "Normales climáticas",
        "text": "Compara un periodo con el clima a largo plazo de un lugar."
      },
      {
        "title": "Gráficos, tablas y exportación",
        "text": "Explora los datos de forma interactiva y descárgalos para tus propios análisis."
      },
      {
        "title": "Libres y abiertos",
        "text": "Los datos se publican bajo la licencia Creative Commons CC BY 4.0."
      }
    ],
    "supportEyebrow": "Comunidad",
    "developersEyebrow": "Desarrolladores",
    "python": "Biblioteca Python",
    "cli": "Línea de comandos",
    "api": "API JSON",
    "datasets": "Conjuntos de datos",
    "mcpEyebrow": "Agentes de IA",
    "mcpTitle": "Pregunta a tu IA por el tiempo.",
    "mcpText": "Conecta Claude, ChatGPT, Copilot y otros agentes de IA a Meteostat mediante nuestro servidor MCP gratuito. Después, solo tienes que preguntar: ¿cuál fue el día más caluroso en Fráncfort en la década de 2020?",
    "mcpUrl": "URL del servidor MCP",
    "mcpDocs": "Configurar tu agente",
    "mapsEyebrow": "Mapas meteorológicos",
    "mapsTitle": "El tiempo en el mapa.",
    "mapsText": "Temperatura, precipitación, viento y más de miles de estaciones meteorológicas de un vistazo. Recorre las últimas horas, cualquier día o mes, o compara con el clima a largo plazo.",
    "mapModes": {
      "observations": { "label": "En vivo", "text": "Últimas observaciones" },
      "hourly": { "label": "Por hora", "text": "Hora a hora" },
      "daily": { "label": "Diario", "text": "Día a día" },
      "monthly": { "label": "Mensual", "text": "Desde 1900" },
      "normals": { "label": "Normales", "text": "{period}" }
    }
  },
  "nl": {
    "$slogan": "Het geheugen van het weer",
    "$heroText": "Weer- en klimaatdatabase met gedetailleerde weergegevens van duizenden weerstations en plaatsen wereldwijd. Bekijk de temperaturen van gisteren of ontdek het weer van eeuwen geleden.",
    "myLocation": "Mijn locatie",
    "findStations": "Stations zoeken",
    "$sections": [
      {
        "title": "Mogelijk gemaakt door jou.",
        "text": "Meteostat biedt open weer- en klimaatgegevens voor iedereen. Word supporter en steun Meteostat in zijn missie om meteorologische gegevens te democratiseren. Jouw donatie steunt ook tientallen onderwijs- en onderzoeksprojecten die afhankelijk zijn van Meteostat-gegevens."
      },
      {
        "title": "Gemaakt voor ontwikkelaars.",
        "text": "Meteostat is een van de grootste aanbieders van open weer- en klimaatgegevens. Krijg toegang tot langjarige tijdreeksen van duizenden weerstations en integreer Meteostat-gegevens in je producten, applicaties en workflows. Dankzij ons opendatabeleid is Meteostat een ideale gegevensbron voor onderzoeks- en onderwijsprojecten."
      }
    ],
    "eyebrow": "Open weer- en klimaatgegevens",
    "$features": [
      {
        "title": "Stations wereldwijd",
        "text": "Waarnemingen per uur, dag en maand van duizenden weerstations."
      },
      {
        "title": "Klimaatnormalen",
        "text": "Vergelijk een periode met het langjarige klimaat van een plaats."
      },
      {
        "title": "Grafieken, tabellen en export",
        "text": "Verken de gegevens interactief en download ze voor je eigen analyses."
      },
      {
        "title": "Vrij en open",
        "text": "De gegevens worden gepubliceerd onder de licentie Creative Commons CC BY 4.0."
      }
    ],
    "supportEyebrow": "Community",
    "developersEyebrow": "Ontwikkelaars",
    "python": "Python-bibliotheek",
    "cli": "Opdrachtregel",
    "api": "JSON-API",
    "datasets": "Datasets",
    "mcpEyebrow": "AI-agents",
    "mcpTitle": "Vraag je AI naar het weer.",
    "mcpText": "Verbind Claude, ChatGPT, Copilot en andere AI-agents met Meteostat via onze gratis MCP-server. Vraag daarna gewoon: wat was de warmste dag in Frankfurt in de jaren 2020?",
    "mcpUrl": "URL van de MCP-server",
    "mcpDocs": "Je agent instellen",
    "mapsEyebrow": "Weerkaarten",
    "mapsTitle": "Het weer op de kaart.",
    "mapsText": "Temperatuur, neerslag, wind en meer van duizenden weerstations in één oogopslag. Blader door de afgelopen uren, elke dag of maand, of vergelijk met het langjarige klimaat.",
    "mapModes": {
      "observations": { "label": "Live", "text": "Nieuwste waarnemingen" },
      "hourly": { "label": "Per uur", "text": "Uur voor uur" },
      "daily": { "label": "Dagelijks", "text": "Dag voor dag" },
      "monthly": { "label": "Maandelijks", "text": "Sinds 1900" },
      "normals": { "label": "Normalen", "text": "{period}" }
    }
  },
  "fr": {
    "$slogan": "La mémoire de la météo",
    "$heroText": "Base de données météorologiques et climatiques offrant des données détaillées pour des milliers de stations météo et de lieux dans le monde entier. Consultez les températures d'hier ou découvrez le temps qu'il faisait il y a des siècles.",
    "myLocation": "Ma Position",
    "findStations": "Trouver des stations",
    "$sections": [
      {
        "title": "Propulsé par vous.",
        "text": "Meteostat fournit des données météorologiques et climatiques ouvertes à tous. Devenez mécène et soutenez Meteostat dans sa mission de démocratisation des données météorologiques. Votre don soutient également des dizaines de projets éducatifs et de recherche qui s'appuient sur les données de Meteostat."
      },
      {
        "title": "Conçu pour les développeurs.",
        "text": "Meteostat est l'un des plus grands fournisseurs de données météorologiques et climatiques ouvertes. Accédez à des séries temporelles longues de milliers de stations météo et intégrez les données de Meteostat dans vos produits, applications et flux de travail. Grâce à notre politique de données ouvertes, Meteostat est une source de données idéale pour les projets de recherche et d'enseignement."
      }
    ],
    "eyebrow": "Données météo et climatiques ouvertes",
    "$features": [
      {
        "title": "Stations dans le monde entier",
        "text": "Observations horaires, journalières et mensuelles de milliers de stations météo."
      },
      {
        "title": "Normales climatiques",
        "text": "Comparez une période avec le climat à long terme d’un lieu."
      },
      {
        "title": "Graphiques, tableaux et export",
        "text": "Explorez les données de manière interactive et téléchargez-les pour vos propres analyses."
      },
      {
        "title": "Libres et ouvertes",
        "text": "Les données sont publiées sous la licence Creative Commons CC BY 4.0."
      }
    ],
    "supportEyebrow": "Communauté",
    "developersEyebrow": "Développeurs",
    "python": "Bibliothèque Python",
    "cli": "Ligne de commande",
    "api": "API JSON",
    "datasets": "Jeux de données",
    "mcpEyebrow": "Agents IA",
    "mcpTitle": "Interrogez votre IA sur la météo.",
    "mcpText": "Connectez Claude, ChatGPT, Copilot et d’autres agents IA à Meteostat grâce à notre serveur MCP gratuit. Demandez ensuite simplement : quel a été le jour le plus chaud à Francfort dans les années 2020 ?",
    "mcpUrl": "URL du serveur MCP",
    "mcpDocs": "Configurer votre agent",
    "mapsEyebrow": "Cartes météo",
    "mapsTitle": "La météo sur la carte.",
    "mapsText": "Température, précipitations, vent et plus encore de milliers de stations météo en un coup d’œil. Parcourez les dernières heures, n’importe quel jour ou mois, ou comparez avec le climat à long terme.",
    "mapModes": {
      "observations": { "label": "En direct", "text": "Dernières observations" },
      "hourly": { "label": "Horaire", "text": "Heure par heure" },
      "daily": { "label": "Quotidien", "text": "Jour après jour" },
      "monthly": { "label": "Mensuel", "text": "Depuis 1900" },
      "normals": { "label": "Normales", "text": "{period}" }
    }
  },
  "pt": {
    "$slogan": "O arquivo do tempo",
    "$heroText": "Base de dados meteorológicos e climáticos com dados detalhados de milhares de estações meteorológicas e locais em todo o mundo. Consulte as temperaturas de ontem ou descubra o tempo de há séculos.",
    "myLocation": "A minha localização",
    "findStations": "Encontrar estações",
    "$sections": [
      {
        "title": "Graças a si.",
        "text": "O Meteostat disponibiliza dados meteorológicos e climáticos abertos para todos. Torne-se apoiante e ajude o Meteostat na sua missão de democratizar os dados meteorológicos. O seu donativo apoia também dezenas de projetos educativos e de investigação que dependem dos dados do Meteostat."
      },
      {
        "title": "Feito para programadores.",
        "text": "O Meteostat é um dos maiores fornecedores de dados meteorológicos e climáticos abertos. Aceda a séries temporais longas de milhares de estações meteorológicas e integre os dados do Meteostat nos seus produtos, aplicações e fluxos de trabalho. Graças à nossa política de dados abertos, o Meteostat é uma fonte de dados ideal para projetos de investigação e educação."
      }
    ],
    "eyebrow": "Dados meteorológicos e climáticos abertos",
    "$features": [
      {
        "title": "Estações em todo o mundo",
        "text": "Observações horárias, diárias e mensais de milhares de estações meteorológicas."
      },
      {
        "title": "Normais climatológicas",
        "text": "Compare um período com o clima de longo prazo de um local."
      },
      {
        "title": "Gráficos, tabelas e exportação",
        "text": "Explore os dados de forma interativa e descarregue-os para as suas análises."
      },
      {
        "title": "Livres e abertos",
        "text": "Os dados são publicados sob a licença Creative Commons CC BY 4.0."
      }
    ],
    "supportEyebrow": "Comunidade",
    "developersEyebrow": "Programadores",
    "python": "Biblioteca Python",
    "cli": "Linha de comandos",
    "api": "API JSON",
    "datasets": "Conjuntos de dados",
    "mcpEyebrow": "Agentes de IA",
    "mcpTitle": "Pergunte à sua IA sobre o tempo.",
    "mcpText": "Ligue o Claude, o ChatGPT, o Copilot e outros agentes de IA ao Meteostat através do nosso servidor MCP gratuito. Depois, basta perguntar: qual foi o dia mais quente em Frankfurt na década de 2020?",
    "mcpUrl": "URL do servidor MCP",
    "mcpDocs": "Configurar o seu agente",
    "mapsEyebrow": "Mapas meteorológicos",
    "mapsTitle": "O tempo no mapa.",
    "mapsText": "Temperatura, precipitação, vento e muito mais de milhares de estações meteorológicas num relance. Percorra as últimas horas, qualquer dia ou mês, ou compare com o clima de longo prazo.",
    "mapModes": {
      "observations": { "label": "Ao vivo", "text": "Últimas observações" },
      "hourly": { "label": "Por hora", "text": "Hora a hora" },
      "daily": { "label": "Diário", "text": "Dia a dia" },
      "monthly": { "label": "Mensal", "text": "Desde 1900" },
      "normals": { "label": "Normais", "text": "{period}" }
    }
  },
  "ru": {
    "$slogan": "Летопись погоды",
    "$heroText": "База данных о погоде и климате с подробными данными тысяч метеостанций и мест по всему миру. Узнайте, какой была температура вчера или какая погода была столетия назад.",
    "myLocation": "Мое местоположение",
    "findStations": "Найти станции",
    "$sections": [
      {
        "title": "Благодаря вам.",
        "text": "Meteostat предоставляет открытые данные о погоде и климате для всех. Станьте меценатом и поддержите Meteostat в его миссии сделать метеорологические данные общедоступными. Ваше пожертвование также поддерживает десятки образовательных и исследовательских проектов, которые используют данные Meteostat."
      },
      {
        "title": "Создано для разработчиков.",
        "text": "Meteostat — один из крупнейших поставщиков открытых данных о погоде и климате. Получите доступ к многолетним временным рядам тысяч метеостанций и интегрируйте данные Meteostat в свои продукты, приложения и рабочие процессы. Благодаря нашей политике открытых данных Meteostat — идеальный источник данных для исследовательских и образовательных проектов."
      }
    ],
    "eyebrow": "Открытые данные о погоде и климате",
    "$features": [
      {
        "title": "Станции по всему миру",
        "text": "Почасовые, суточные и месячные наблюдения тысяч метеостанций."
      },
      {
        "title": "Климатические нормы",
        "text": "Сравните период с многолетним климатом места."
      },
      {
        "title": "Графики, таблицы и экспорт",
        "text": "Изучайте данные интерактивно и скачивайте их для собственного анализа."
      },
      {
        "title": "Свободные и открытые",
        "text": "Данные публикуются под лицензией Creative Commons CC BY 4.0."
      }
    ],
    "supportEyebrow": "Сообщество",
    "developersEyebrow": "Разработчикам",
    "python": "Библиотека Python",
    "cli": "Командная строка",
    "api": "JSON API",
    "datasets": "Наборы данных",
    "mcpEyebrow": "ИИ-агенты",
    "mcpTitle": "Спросите свой ИИ о погоде.",
    "mcpText": "Подключите Claude, ChatGPT, Copilot и других ИИ-агентов к Meteostat через наш бесплатный MCP-сервер. Затем просто спросите: какой день был самым жарким во Франкфурте в 2020-х годах?",
    "mcpUrl": "URL MCP-сервера",
    "mcpDocs": "Настроить агента",
    "mapsEyebrow": "Карты погоды",
    "mapsTitle": "Погода на карте.",
    "mapsText": "Температура, осадки, ветер и многое другое с тысяч метеостанций — с одного взгляда. Листайте последние часы, любой день или месяц или сравнивайте с многолетним климатом.",
    "mapModes": {
      "observations": { "label": "Сейчас", "text": "Последние наблюдения" },
      "hourly": { "label": "По часам", "text": "Час за часом" },
      "daily": { "label": "По дням", "text": "День за днём" },
      "monthly": { "label": "По месяцам", "text": "С 1900 года" },
      "normals": { "label": "Нормы", "text": "{period}" }
    }
  }
}
</i18n>
