<template>
  <div class="source-note small text-muted mt-3 px-1">
    <a :href="sourceUrl" target="_blank" rel="noopener">{{ source }}</a>
    <template v-if="date"> · {{ t('modified', { date }) }}</template>
    · <a :href="editUrl" target="_blank" rel="noopener">{{ t('edit') }}</a>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed } from 'vue';
import { useI18n } from 'vue-i18n';

/**
 * Where the meta data of a place or station comes from, when it last changed and where to correct it
 * (GeoNames for places, CC BY 4.0; the weather-stations repository for stations)
 */
export default defineComponent({
  name: 'SourceNote',

  props: {
    /** Name of the source, e.g. GeoNames */
    source: { type: String, required: true },
    sourceUrl: { type: String, required: true },
    /** Where to correct the record */
    editUrl: { type: String, required: true },
    /** Last change: ISO date or date-time */
    modified: { type: String, default: null }
  },

  setup(props) {
    const { t, locale } = useI18n();
    const date = computed(() => {
      if (!props.modified) return null;
      const value = new Date(props.modified.length === 10 ? `${props.modified}T00:00:00Z` : props.modified);
      if (Number.isNaN(value.getTime())) return null;
      return new Intl.DateTimeFormat(locale.value, { dateStyle: 'medium', timeZone: 'UTC' }).format(value);
    });
    return { t, date };
  }
});
</script>

<style scoped>
.source-note a {
  color: inherit;
  text-decoration: underline;
}
</style>

<i18n lang="json">
{
  "en": {
    "modified": "Changed {date}",
    "edit": "Edit"
  },
  "de": {
    "modified": "Geändert am {date}",
    "edit": "Bearbeiten"
  },
  "it": {
    "modified": "Modificato il {date}",
    "edit": "Modifica"
  },
  "es": {
    "modified": "Modificado el {date}",
    "edit": "Editar"
  },
  "nl": {
    "modified": "Gewijzigd op {date}",
    "edit": "Bewerken"
  },
  "fr": {
    "modified": "Modifié le {date}",
    "edit": "Modifier"
  },
  "pt": {
    "modified": "Alterado em {date}",
    "edit": "Editar"
  },
  "ru": {
    "modified": "Изменено {date}",
    "edit": "Изменить"
  }
}
</i18n>
