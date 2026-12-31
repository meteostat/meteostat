<template>
  <div ref="root" class="export" @keydown.esc="close(true)">
    <button
      ref="toggle"
      type="button"
      class="export-toggle"
      aria-haspopup="dialog"
      :aria-expanded="open"
      :aria-label="t('export')"
      :title="t('export')"
      :disabled="!parameters.length"
      @click="open = !open"
    >
      <icon :icon="['fas', 'download']" />
    </button>

    <div v-if="open" class="export-popover" role="dialog" :aria-label="t('export')">
      <button v-for="format in formats" :key="format.type" type="button" :disabled="!!busy" @click="save(format.type)">
        <span class="export-type">{{ format.type }}</span>
        <span>
          <strong>{{ format.name }}</strong>
          <small>{{ format.hint }}</small>
        </span>
        <span v-if="busy === format.type" class="spinner-border spinner-border-sm" />
      </button>
      <p v-if="failed" role="alert">{{ t('history.export.failed') }}</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { useI18n } from 'vue-i18n';
import { downloadBlob } from '~/utils/download';
import type { Parameter, Row, SeriesMeta } from '~/utils/meteostat';
import { SITE_URL } from '~/seo/meta';
import { useLocation } from './context';
import { fileName, toCsv, toJson, toSheets, type ExportInfo, type ExportResolution } from './export';
import { useFormat } from './format';
import { periodLabel } from './text';

/** Downloads the data shown as a file */
const props = defineProps<{
  rows: Row[];
  parameters: Parameter[];
  meta: SeriesMeta | null;
  resolution: ExportResolution;
  /** Of the hours */
  timezone?: string | null;
}>();
const { t } = useI18n();
const { name, source, tabLink } = useLocation();
const { monthNames } = useFormat();
const isNormals = computed(() => props.resolution === 'normals');

const formats = computed(() => [
  { type: 'xlsx' as const, name: 'Excel', hint: t('history.export.xlsx') },
  { type: 'csv' as const, name: 'CSV', hint: t('history.export.csv') },
  { type: 'json' as const, name: 'JSON', hint: t('history.export.json') }
]);
type Format = 'xlsx' | 'csv' | 'json';

/* Popover ----------------------------------------------------------------------- */

const root = ref<HTMLElement>();
const toggle = ref<HTMLElement>();
const open = ref(false);
function close(focus = false) {
  if (open.value && focus) toggle.value?.focus();
  open.value = false;
  failed.value = false;
}
const outside = (event: PointerEvent) => {
  if (!root.value?.contains(event.target as Node)) close();
};
onMounted(() => document.addEventListener('pointerdown', outside));
onBeforeUnmount(() => document.removeEventListener('pointerdown', outside));

/* Files ------------------------------------------------------------------------------ */

const busy = ref<Format | null>(null);
const failed = ref(false);

const info = computed<ExportInfo>(() => ({
  name: name.value,
  station: source.value.station,
  latitude: source.value.lat,
  longitude: source.value.lon,
  resolution: props.resolution,
  period: isNormals.value ? props.meta?.period : undefined,
  timezone: props.timezone ?? null,
  units: props.meta?.units ?? {},
  attribution: props.meta?.attribution ? props.meta.attribution.split(', ') : [],
  licenses: (props.meta?.licenses ?? []).map(({ name, url }) => ({ name, url }))
}));

async function toExcel(): Promise<Blob> {
  // Only loaded when it's needed
  const { default: writeExcelFile } = await import('write-excel-file/universal-single-thread');
  const { station, latitude, longitude, timezone, period, attribution, licenses } = info.value;
  const details: Array<[string, string | null]> = [
    [t(station ? 'weatherStation' : 'place'), station ? `${name.value} (${station})` : name.value],
    [t('history.export.coordinates'), `${latitude}, ${longitude}`],
    isNormals.value
      ? [t('climate.normals'), period ? periodLabel([period.start, period.end]) : null]
      : [t('history.resolution'), t(`history.${props.resolution}`)],
    [t('history.export.timezone'), timezone],
    [t('about.sources'), attribution.join(', ')],
    [t('history.export.license'), licenses.map(({ name, url }) => (url ? `${name} (${url})` : name)).join(', ')],
    ['Meteostat', SITE_URL + tabLink(isNormals.value ? 'climate' : 'history').path]
  ];
  const sheets = toSheets(props.rows, props.parameters, info.value, {
    time: isNormals.value ? t('climate.month') : t(props.resolution === 'hourly' ? '$params.time' : '$params.date'),
    data: t('data'),
    info: 'Info',
    parameter: (key) => t(key === 'coco' ? '$meteo.weather' : `$params.${key}`),
    condition: (code) => (code >= 1 && code <= 27 ? t(`conditions.${code}`) : null),
    months: monthNames('long'),
    details: details.filter((row): row is [string, string] => !!row[1])
  });
  return writeExcelFile(sheets).toBlob();
}

async function save(type: Format) {
  busy.value = type;
  failed.value = false;
  try {
    const blob =
      type === 'xlsx'
        ? await toExcel()
        : type === 'csv'
          ? new Blob([toCsv(props.rows, props.parameters)], { type: 'text/csv;charset=utf-8' })
          : new Blob([toJson(props.rows, props.parameters, info.value)], { type: 'application/json' });
    downloadBlob(blob, `${fileName(info.value, props.rows)}.${type}`);
    close(true);
  } catch {
    failed.value = true;
  } finally {
    busy.value = null;
  }
}
</script>

<style lang="scss" scoped>
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

.export {
  position: relative;
}

// Like the date field
.export-toggle {
  width: 40px;
  height: 38px;
  border: 1px solid var(--ms-border-strong);
  border-radius: 9px;
  background: #fff;
  color: var(--ms-muted);
  font-size: 0.875rem;
  transition:
    border-color 0.15s,
    box-shadow 0.15s;

  &:hover:not(:disabled) {
    border-color: var(--ms-subtle);
    color: var(--ms-ink);
  }

  &:focus-visible,
  &[aria-expanded='true'] {
    border-color: $primary;
    outline: 0;
    box-shadow: 0 0 0 3px rgba(var(--ms-primary-rgb), 0.15);
  }

  &:disabled {
    opacity: 0.45;
  }
}

.export-popover {
  position: absolute;
  z-index: 20;
  top: calc(100% + 8px);
  right: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
  width: 340px;
  max-width: calc(100vw - 2rem);
  padding: 0.6rem;
  border: 1px solid var(--ms-border);
  border-radius: 14px;
  background: #fff;
  box-shadow: 0 18px 48px -12px rgb(15 27 45 / 25%);

  button {
    display: flex;
    gap: 0.85rem;
    align-items: center;
    padding: 0.6rem;
    border: 0;
    border-radius: 9px;
    background: transparent;
    text-align: left;

    &:hover:not(:disabled),
    &:focus-visible {
      outline: 0;
      background: var(--ms-surface-2);
    }
  }

  strong,
  small {
    display: block;
    line-height: 1.35;
  }

  strong {
    color: var(--ms-ink);
    font-size: 0.9rem;
    font-weight: 600;
  }

  small {
    color: var(--ms-muted);
    font-size: 0.78rem;
  }

  .spinner-border {
    flex-shrink: 0;
    margin-left: auto;
    color: $primary;
  }

  p {
    margin: 0.25rem 0.6rem 0.4rem;
    color: $danger;
    font-size: 0.8rem;
  }
}

.export-type {
  flex: 0 0 46px;
  padding: 0.55rem 0;
  border-radius: 8px;
  background: rgba(var(--ms-primary-rgb), 0.1);
  color: $primary;
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.03em;
  text-align: center;
  text-transform: uppercase;
}
</style>

<i18n src="./location.i18n.json" />
<i18n src="../../i18n/conditions.json" />
