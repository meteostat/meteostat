<template>
  <footer class="footer mt-auto py-3 bg-light">
    <div class="container-fluid p-3 p-md-5">
      <ul class="d-md-flex align-items-center text-center flex-wrap pb-4 m-0">
        <li class="d-inline-block">
          <router-link :to="$lp('/about')">
            {{ t('aboutMeteostat') }}
          </router-link>
        </li>
        <li class="d-inline-block ms-3">
          <router-link to="/docs">
            {{ t('documentation') }}
          </router-link>
        </li>
        <li class="d-inline-block ms-3">
          <router-link :to="$lp('/sponsor')">
            {{ t('sponsor') }}
          </router-link>
        </li>
        <li class="d-block mt-3 my-md-0 ms-md-4">
          <router-link
            :to="$lp('/support')"
            tag="button"
            class="btn btn-light bg-transparent btn-sm border w-100"
            data-toggle="modal"
            data-target="#contact"
          >
            <icon :icon="['fas', 'comment-alt']" class="me-2" />
            {{ t('support') }}
          </router-link>
        </li>
        <li class="w-100 d-md-none" />
        <li class="d-inline-block mt-3 mt-md-0 ms-md-auto fs-4">
          <a href="https://github.com/meteostat" v-tooltip="'GitHub'" aria-label="GitHub">
            <icon :icon="['fab', 'github']" />
          </a>
        </li>
        <li class="d-inline-block mt-3 mt-md-0 ms-3 fs-4">
          <a href="https://www.linkedin.com/company/meteostat/" v-tooltip="'LinkedIn'" aria-label="LinkedIn">
            <icon :icon="['fab', 'linkedin']" />
          </a>
        </li>
        <li class="d-inline-block mt-3 mt-md-0 ms-3 fs-4">
          <a href="https://www.patreon.com/meteostat" v-tooltip="'Patreon'" aria-label="Patreon">
            <icon :icon="['fab', 'patreon']" />
          </a>
        </li>
      </ul>
      <!-- Gold sponsors, up to 3 at a time (picked on the client, so pre-rendered pages hydrate cleanly) -->
      <div v-if="footerSponsors.length" class="footer-sponsors mb-3">
        <span>{{ t('sponsoredBy') }}:</span>
        <sponsor-logos :sponsors="footerSponsors" :size="16" />
      </div>
      <div class="mb-3">
        <span class="me-2"> {{ t('language') }}: </span>
        <div class="dropdown d-inline">
          <button type="button" class="dropdown-toggle footer-link" data-bs-toggle="dropdown" aria-expanded="false">
            {{ lang.name }}
          </button>
          <div class="dropdown-menu">
            <a v-for="language in languages" :key="language" class="dropdown-item" :href="i18nLink(language.locale)">
              {{ language.name }}
            </a>
          </div>
        </div>
      </div>
      <i18n-t keypath="$legal" tag="small">
        <template #legal>
          <a href="/docs/imprint">
            {{ t('legalDisclosure') }}
          </a>
        </template>
        <template #privacy>
          <a href="/docs/privacy">
            {{ t('privacy') }}
          </a>
        </template>
      </i18n-t>
      <!-- Only where Google's consent message applies (EEA, UK, CH) -->
      <small v-if="consentApplies">
        ·
        <button
          type="button"
          class="footer-link"
          @click="showConsentSettings"
        >
          {{ t('privacySettings') }}
        </button>
      </small>
      <br />
      <i18n-t keypath="$sources" tag="small">
        <template #noaa>
          <a href="https://www.noaa.gov/" target="_blank" rel="noreferrer nofollow">NOAA</a>
        </template>
        <template #dwd>
          <a href="https://www.dwd.de/" target="_blank" rel="noreferrer nofollow">Deutscher Wetterdienst</a>
        </template>
        <template #ec>
          <a href="https://weather.gc.ca/" target="_blank" rel="noreferrer nofollow">Environment Canada</a>
        </template>
        <template #sources>
          <router-link to="/docs/providers">
            {{ t('sources') }}
          </router-link>
        </template>
      </i18n-t>
    </div>
  </footer>
</template>

<script lang="ts">
import { defineComponent, ref, computed, onMounted, Ref } from 'vue';
import { useRouter, useRoute, RouteLocationNormalizedLoaded } from 'vue-router';
import { useHead } from '@unhead/vue';
import { useI18n } from 'vue-i18n';
import { SUPPORTED_LANGUAGES } from '~/i18n/locales';
import { alternateLinks } from '~/seo/meta';
import { onConsentApplies, showConsentSettings } from '~/utils/consent';
import SponsorLogos from '~/components/SponsorLogos.vue';
import { sponsorGroups } from '~/sponsors/data';
import type { Sponsor } from '~/sponsors';

/** Gold sponsors shown in the footer at a time */
const FOOTER_SPONSORS = 3;

export default defineComponent({
  name: 'Footer',

  components: { SponsorLogos },

  setup(): Record<string, any> {
    const router = useRouter();
    const route = useRoute();
    const { t, locale } = useI18n();

    // Get current language
    const languages = SUPPORTED_LANGUAGES;
    const lang = languages.filter((l) => l.locale === locale.value)[0];

    // Translateable routes
    const translateableRoutes = ['Home', 'Station', 'Stations', 'Place', 'Maps', 'Sponsor', 'About', 'Support'];

    // Current router path
    let path: Ref<string | null> = ref(null);

    const updatePath = (to: RouteLocationNormalizedLoaded) => {
      path.value = translateableRoutes.includes(String(to.name))
        ? String(to.path).replace(/^\/[a-z]{2}(?=\/|$)/, '') || '/'
        : null;
    };

    router.beforeEach(updatePath);
    updatePath(route);

    // Get alternate i18n links
    const i18nLink = (l: string): string => {
      return path.value ? `/${l}${path.value}` : `/${l}`;
    };

    // hreflang alternates (all languages + x-default), updated on navigation
    useHead({
      link: computed(() => (path.value !== null ? alternateLinks(path.value === '/' ? '' : path.value) : []))
    });

    // Link to change the ad consent (client-only, known once Google's consent script has loaded)
    const consentApplies = ref(false);
    onMounted(() => onConsentApplies(() => (consentApplies.value = true)));

    // Rotating Gold sponsors
    const footerSponsors: Ref<Sponsor[]> = ref([]);
    onMounted(() => {
      footerSponsors.value = [...sponsorGroups.gold]
        .map((sponsor) => ({ sponsor, order: Math.random() }))
        .sort((a, b) => a.order - b.order)
        .slice(0, FOOTER_SPONSORS)
        .map(({ sponsor }) => sponsor);
    });

    return { t, lang, languages, i18nLink, consentApplies, showConsentSettings, footerSponsors };
  }
});
</script>

<style lang="scss">
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

footer {
  border-top: 1px solid #eee;
  font-size: 85%;
}

footer a {
  font-weight: 500;
  color: $dark;
}

footer a:hover,
footer .footer-link:hover {
  color: $blue;
}

// Button that looks like the footer links
footer .footer-link {
  padding: 0;
  border: 0;
  background: none;
  font-weight: 500;
  color: $dark;
}

footer ul {
  list-style: none;
  padding-left: 0;
}

footer .footer-sponsors {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
}

footer ul a > i {
  font-size: 24px;
}
</style>

<i18n>
{
  "en": {
    "privacySettings": "Privacy settings",
    "aboutMeteostat": "About Meteostat",
    "developers": "Developers",
    "language": "Language",
    "legalDisclosure": "Imprint",
    "privacy": "Privacy",
    "sources": "sources",
    "$legal": "Copyright © Meteostat. {legal} & {privacy}.",
    "$sources": "Weather data provided by {noaa}, {dwd} and {ec}. Learn more about our {sources}."
  },
  "de": {
    "privacySettings": "Datenschutz-Einstellungen",
    "aboutMeteostat": "Über Meteostat",
    "developers": "Entwickler",
    "language": "Sprache",
    "legalDisclosure": "Impressum",
    "privacy": "Datenschutz",
    "sources": "Quellen",
    "$legal": "Copyright © Meteostat. {legal} & {privacy}.",
    "$sources": "Wetterdaten bereitgestellt von {noaa}, {dwd} und {ec}. Erfahren Sie mehr über unsere {sources}."
  },
  "it": {
    "privacySettings": "Impostazioni privacy",
    "aboutMeteostat": "Informazioni su Meteostat",
    "developers": "Sviluppatori",
    "language": "Lingua",
    "legalDisclosure": "Note legali",
    "privacy": "Privacy",
    "sources": "fonti",
    "$legal": "Copyright © Meteostat. {legal} & {privacy}.",
    "$sources": "Dati meteo forniti da {noaa}, {dwd} e {ec}. Scopri di più sulle nostre {sources}."
  },
  "es": {
    "privacySettings": "Configuración de privacidad",
    "aboutMeteostat": "Acerca de Meteostat",
    "developers": "Desarrolladores",
    "language": "Idioma",
    "legalDisclosure": "Aviso legal",
    "privacy": "Privacidad",
    "sources": "fuentes",
    "$sources": "Datos meteorológicos proporcionados por {noaa}, {dwd} y {ec}. Más información sobre nuestras {sources}.",
    "$legal": "Copyright © Meteostat. {legal} & {privacy}."
  },
  "nl": {
    "privacySettings": "Privacy-instellingen",
    "aboutMeteostat": "Over Meteostat",
    "developers": "Ontwikkelaars",
    "language": "Taal",
    "legalDisclosure": "Colofon",
    "privacy": "Privacy",
    "sources": "bronnen",
    "$legal": "Copyright © Meteostat. {legal} & {privacy}.",
    "$sources": "Weergegevens verstrekt door {noaa}, {dwd} en {ec}. Meer informatie over onze {sources}."
  },
  "fr": {
    "privacySettings": "Paramètres de confidentialité",
    "aboutMeteostat": "À propos de Meteostat",
    "developers": "Développeurs",
    "language": "Langue",
    "legalDisclosure": "Mentions légales",
    "privacy": "Confidentialité",
    "sources": "sources",
    "$legal": "Copyright © Meteostat. {legal} & {privacy}.",
    "$sources": "Données météorologiques fournies par {noaa}, {dwd} et {ec}. En savoir plus sur nos {sources}."
  },
  "pt": {
    "privacySettings": "Definições de privacidade",
    "aboutMeteostat": "Sobre o Meteostat",
    "developers": "Programadores",
    "language": "Idioma",
    "legalDisclosure": "Aviso legal",
    "privacy": "Privacidade",
    "sources": "fontes",
    "$legal": "Copyright © Meteostat. {legal} & {privacy}.",
    "$sources": "Dados meteorológicos fornecidos por {noaa}, {dwd} e {ec}. Saiba mais sobre as nossas {sources}."
  },
  "ru": {
    "privacySettings": "Настройки конфиденциальности",
    "aboutMeteostat": "О Meteostat",
    "developers": "Разработчики",
    "language": "Язык",
    "legalDisclosure": "Правовая информация",
    "privacy": "Конфиденциальность",
    "sources": "источниках",
    "$legal": "Copyright © Meteostat. {legal} & {privacy}.",
    "$sources": "Погодные данные предоставлены {noaa}, {dwd} и {ec}. Узнайте больше о наших {sources}."
  }
}
</i18n>
