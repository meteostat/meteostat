<template>
  <div class="offcanvas-header">
    <h2 class="settings-title">
      <icon :icon="['fas', 'cog']" />
      {{ t('settings') }}
    </h2>
    <button type="button" class="settings-close" data-bs-dismiss="offcanvas" :aria-label="t('close')">
      <svg
        viewBox="0 0 24 24"
        width="18"
        height="18"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
      >
        <path d="M6 6l12 12M18 6 6 18" />
      </svg>
    </button>
  </div>
  <div class="offcanvas-body settings-body">
    <!-- Language: reloads the current page under the chosen locale -->
    <div class="settings-group mb-3">
      <label class="setting" for="setting-language">
        <span class="setting-text">
          <span class="setting-title">{{ t('language') }}</span>
          <span class="setting-description">{{ t('languageText') }}</span>
        </span>
        <select id="setting-language" class="form-select setting-select" :value="locale" @change="changeLanguage">
          <option v-for="language in languages" :key="language.locale" :value="language.locale" :lang="language.locale">
            {{ language.name }}
          </option>
        </select>
      </label>
    </div>
    <div class="settings-group">
      <label v-for="item in items" :key="item.id" class="setting" :for="`setting-${item.id}`">
        <span class="setting-text">
          <span class="setting-title">{{ t(item.title) }}</span>
          <span class="setting-description">{{ t(item.text) }}</span>
        </span>
        <span class="form-check form-switch">
          <input
            :id="`setting-${item.id}`"
            v-model="settings[item.id]"
            class="form-check-input"
            type="checkbox"
            role="switch"
          >
        </span>
      </label>
    </div>
  </div>
  <div class="settings-footer">
    <button class="settings-reset" type="button" @click="resetSettings()">
      <icon :icon="['fas', 'trash']" />
      {{ t('reset') }}
    </button>
  </div>
</template>

<script lang="ts">
import { defineComponent, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import { SUPPORTED_LANGUAGES } from '~/i18n/locales';
import { useSettingsStore } from '../stores/settings';

export default defineComponent({
  name: 'Settings',

  emits: ['change'],

  setup(_, { emit }): Record<string, any> {
    const { t, locale } = useI18n();
    const settings = useSettingsStore();

    watch(
      () => settings.$state,
      () => emit('change'),
      { deep: true }
    );

    // Order and labels of the switches (i18n keys below)
    const items = [
      { id: 'imperial', title: 'imperialUnits', text: 'imperialUnitsText' },
      { id: 'model', title: 'modelData', text: 'modelDataText' },
      { id: 'timezone', title: 'localTimeZone', text: 'localTimeZoneText' }
    ] as const;

    return { t, locale, settings, items, languages: SUPPORTED_LANGUAGES };
  },

  methods: {
    /** Same page (incl. query) in another language; a full load, as messages are loaded per page */
    changeLanguage(event: Event): void {
      const target = (event.target as HTMLSelectElement).value;
      if (target === this.locale) return;
      const { pathname, search, hash } = window.location;
      const path = pathname.replace(/^\/[a-z]{2}(?=\/|$)/, '') || '/';
      window.location.assign(`/${target}${path === '/' ? '/' : path}${search}${hash}`);
    },

    resetSettings(): void {
      window.localStorage.removeItem('settings');
      this.$router.go(0);
    }
  }
});
</script>

<i18n>
{
  "en": {
    "imperialUnits": "Imperial Units",
    "imperialUnitsText": "Use imperial units (Fahrenheit, inches) for weather data. Meteostat uses the metric system by default.",
    "modelData": "Model Data",
    "modelDataText": "Fill gaps in time series by replacing missing observations with (less accurate) model data.",
    "localTimeZone": "Local Time Zone",
    "localTimeZoneText": "Show hourly weather data in the local time zone of the respective weather station or place. Otherwise, hourly data is shown in Coordinated Universal Time (UTC).",
    "reset": "Reset",
    "language": "Language",
    "languageText": "Language of the Meteostat website."
  },
  "de": {
    "imperialUnits": "Imperiale Einheiten",
    "imperialUnitsText": "Imperiale Einheiten (Fahrenheit, Zoll) für Wetterdaten verwenden. Meteostat verwendet standardmäßig das metrische System.",
    "modelData": "Modelldaten",
    "modelDataText": "Lücken in Zeitreihen füllen, indem fehlende Beobachtungen durch (weniger genaue) Modelldaten ersetzt werden.",
    "localTimeZone": "Lokale Zeitzone",
    "localTimeZoneText": "Stündliche Wetterdaten in der lokalen Zeitzone der jeweiligen Wetterstation bzw. des Ortes anzeigen. Andernfalls werden stündliche Daten in koordinierter Weltzeit (UTC) angezeigt.",
    "reset": "Zurücksetzen",
    "language": "Sprache",
    "languageText": "Sprache der Meteostat-Website."
  },
  "it": {
    "imperialUnits": "Unità imperiali",
    "imperialUnitsText": "Usa le unità imperiali (Fahrenheit, pollici) per i dati meteo. Meteostat utilizza il sistema metrico per impostazione predefinita.",
    "modelData": "Dati del modello",
    "modelDataText": "Riempi le lacune nelle serie temporali sostituendo le osservazioni mancanti con dati del modello (meno precisi).",
    "localTimeZone": "Fuso orario locale",
    "localTimeZoneText": "Mostra i dati meteo orari nel fuso orario locale della stazione meteo o del luogo. Altrimenti, i dati orari vengono mostrati nel tempo coordinato universale (UTC).",
    "reset": "Ripristina",
    "language": "Lingua",
    "languageText": "Lingua del sito web di Meteostat."
  },
  "es": {
    "imperialUnits": "Unidades imperiales",
    "imperialUnitsText": "Usa unidades imperiales (Fahrenheit, pulgadas) para los datos meteorológicos. Meteostat utiliza el sistema métrico por defecto.",
    "modelData": "Datos del modelo",
    "modelDataText": "Rellena los huecos en las series temporales sustituyendo las observaciones que faltan por datos del modelo (menos precisos).",
    "localTimeZone": "Zona horaria local",
    "localTimeZoneText": "Muestra los datos meteorológicos horarios en la zona horaria local de la estación meteorológica o del lugar. De lo contrario, los datos horarios se muestran en tiempo universal coordinado (UTC).",
    "reset": "Restablecer",
    "language": "Idioma",
    "languageText": "Idioma del sitio web de Meteostat."
  },
  "nl": {
    "imperialUnits": "Imperiale eenheden",
    "imperialUnitsText": "Gebruik imperiale eenheden (Fahrenheit, inch) voor weergegevens. Meteostat gebruikt standaard het metrische stelsel.",
    "modelData": "Modelgegevens",
    "modelDataText": "Vul gaten in tijdreeksen op door ontbrekende waarnemingen te vervangen door (minder nauwkeurige) modelgegevens.",
    "localTimeZone": "Lokale tijdzone",
    "localTimeZoneText": "Toon uurgegevens in de lokale tijdzone van het betreffende weerstation of de plaats. Anders worden uurgegevens weergegeven in gecoördineerde wereldtijd (UTC).",
    "reset": "Herstellen",
    "language": "Taal",
    "languageText": "Taal van de Meteostat-website."
  },
  "fr": {
    "imperialUnits": "Unités impériales",
    "imperialUnitsText": "Utiliser les unités impériales (Fahrenheit, pouces) pour les données météo. Meteostat utilise le système métrique par défaut.",
    "modelData": "Données de modèle",
    "modelDataText": "Combler les lacunes des séries temporelles en remplaçant les observations manquantes par des données de modèle (moins précises).",
    "localTimeZone": "Fuseau horaire local",
    "localTimeZoneText": "Afficher les données météo horaires dans le fuseau horaire local de la station météo ou du lieu concerné. Sinon, les données horaires sont affichées en temps universel coordonné (UTC).",
    "reset": "Réinitialiser",
    "language": "Langue",
    "languageText": "Langue du site web Meteostat."
  },
  "pt": {
    "imperialUnits": "Unidades imperiais",
    "imperialUnitsText": "Utilizar unidades imperiais (Fahrenheit, polegadas) para os dados meteorológicos. O Meteostat utiliza o sistema métrico por predefinição.",
    "modelData": "Dados de modelo",
    "modelDataText": "Preencher lacunas nas séries temporais substituindo observações em falta por dados de modelo (menos precisos).",
    "localTimeZone": "Fuso horário local",
    "localTimeZoneText": "Mostrar os dados meteorológicos horários no fuso horário local da respetiva estação meteorológica ou local. Caso contrário, os dados horários são apresentados em Tempo Universal Coordenado (UTC).",
    "reset": "Repor",
    "language": "Idioma",
    "languageText": "Idioma do site da Meteostat."
  },
  "ru": {
    "imperialUnits": "Имперские единицы",
    "imperialUnitsText": "Использовать имперские единицы (градусы Фаренгейта, дюймы) для метеоданных. По умолчанию Meteostat использует метрическую систему.",
    "modelData": "Модельные данные",
    "modelDataText": "Заполнять пробелы во временных рядах, заменяя отсутствующие наблюдения (менее точными) модельными данными.",
    "localTimeZone": "Местный часовой пояс",
    "localTimeZoneText": "Показывать почасовые данные в местном часовом поясе соответствующей метеостанции или места. В противном случае почасовые данные отображаются во всемирном координированном времени (UTC).",
    "reset": "Сброс",
    "language": "Язык",
    "languageText": "Язык сайта Meteostat."
  }
}
</i18n>

<style lang="scss" scoped>
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

.settings-title {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  margin: 0;
  color: var(--ms-ink);
  font-size: 1.05rem;
  font-weight: 600;
  letter-spacing: -0.01em;

  svg {
    color: var(--ms-subtle);
    font-size: 0.95rem;
  }
}

.settings-close {
  display: grid;
  margin-left: auto;
  place-items: center;
  width: 36px;
  height: 36px;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--ms-muted);

  &:hover {
    background: var(--ms-surface-2);
    color: var(--ms-ink);
  }
}

.settings-body {
  padding: 1.25rem;
}

/* One card, one row per switch */
.settings-group {
  overflow: hidden;
  border: 1px solid var(--ms-border);
  border-radius: 12px;
  background: #fff;
}

.setting {
  display: flex;
  align-items: flex-start;
  gap: 1rem;
  margin: 0;
  padding: 1rem;
  cursor: pointer;
  transition: background 0.15s;

  & + & {
    border-top: 1px solid var(--ms-border);
  }

  &:hover {
    background: var(--ms-surface);
  }
}

.setting-text {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 0.2rem;
  min-width: 0;
}

.setting-title {
  color: var(--ms-ink);
  font-size: 0.925rem;
  font-weight: 600;
}

.setting-description {
  color: var(--ms-muted);
  font-size: 0.825rem;
  line-height: 1.5;
}

.setting-select {
  flex-shrink: 0;
  align-self: center;
  width: auto;
  min-width: 130px;
  height: 38px;
  padding-top: 0;
  padding-bottom: 0;
  border-color: var(--ms-border);
  border-radius: 10px;
  color: var(--ms-text);
  font-size: 0.9rem;
  font-weight: 500;
  cursor: pointer;

  &:focus {
    border-color: rgba(var(--ms-primary-rgb), 0.55);
    box-shadow: 0 0 0 4px rgba(var(--ms-primary-rgb), 0.12);
  }
}

.form-switch {
  flex-shrink: 0;
  min-height: 0;
  margin: 0.1rem 0 0;
  padding: 0;

  .form-check-input {
    width: 2.5em;
    height: 1.4em;
    margin: 0;
    border-color: var(--ms-border-strong);
    background-color: var(--ms-surface-2);
    cursor: pointer;

    &:checked {
      border-color: $primary;
      background-color: $primary;
    }

    &:focus {
      box-shadow: 0 0 0 4px rgba(var(--ms-primary-rgb), 0.15);
    }
  }
}

.settings-footer {
  flex-shrink: 0;
  padding: 1rem 1.25rem;
  border-top: 1px solid var(--ms-border);
}

.settings-reset {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  width: 100%;
  height: 38px;
  border: 1px solid var(--ms-border);
  border-radius: 10px;
  background: #fff;
  color: var(--ms-muted);
  font-size: 0.9rem;
  font-weight: 500;
  transition: all 0.15s;

  &:hover {
    border-color: rgba($danger, 0.35);
    background: rgba($danger, 0.05);
    color: $danger;
  }
}
</style>
