<template>
  <router-link :to="`/${locale}/station/${station.id}`" class="station-item">
    <img :src="flagUrl(station.country)" :alt="country" :title="country" width="22" height="16" loading="lazy" />
    <span class="station-item-text">
      <span class="station-item-name">{{ station.name }}</span>
      <span class="station-item-meta">{{ meta }}</span>
    </span>
    <span class="station-item-value">
      <strong>{{ value ?? (station.years ? t('years', { n: station.years }) : '–') }}</strong>
      <span v-if="!station.active" class="station-item-inactive">{{ t('inactive') }}</span>
    </span>
  </router-link>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import { flagUrl } from '~/utils/flags';
import { countryName } from '~/utils/countries';
import messages from './stations.i18n.json';
import type { StationRecord } from './directory';

/** Station in a list; `value` replaces the length of its record, e.g. with the elevation */
const props = defineProps<{ station: StationRecord; value?: string }>();
const { t, locale } = useI18n({ messages });

const country = computed(() => countryName(props.station.country, locale.value));
const meta = computed(() => {
  const { id, start, end, active } = props.station;
  if (!start || !end) return `${id} · ${t('noMeasurements')}`;
  const period = active ? t('since', { year: start.slice(0, 4) }) : `${start.slice(0, 4)}–${end.slice(0, 4)}`;
  return `${id} · ${period}`;
});
</script>

<style lang="scss" scoped>
.station-item {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.55rem 1rem;
  color: var(--ms-ink);
  text-decoration: none;

  &:hover,
  &:focus-visible {
    outline: 0;
    background: var(--ms-surface);

    .station-item-name {
      color: var(--ms-primary);
    }
  }

  img {
    flex-shrink: 0;
    border-radius: 2px;
    box-shadow: 0 0 0 1px rgba(15, 27, 45, 0.08);
  }
}

.station-item-text {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
}

.station-item-name {
  overflow: hidden;
  font-size: 0.9rem;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.station-item-meta,
.station-item-inactive {
  color: var(--ms-muted);
  font-size: 0.76rem;
}

.station-item-value {
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  align-items: flex-end;
  font-size: 0.85rem;
  font-variant-numeric: tabular-nums;

  strong {
    font-weight: 600;
  }
}
</style>
