<template>
  <div class="data-table">
    <div class="data-table-controls">
      <label class="data-search">
        <svg
          viewBox="0 0 24 24"
          width="15"
          height="15"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          aria-hidden="true"
        >
          <circle cx="11" cy="11" r="7" />
          <path d="m20 20-3.5-3.5" />
        </svg>
        <input v-model="search" type="search" placeholder="Search parameters" aria-label="Search parameters" />
      </label>
      <select v-model="granularity" class="data-select" aria-label="Filter by granularity">
        <option value="all">All granularities</option>
        <option v-for="g in allGranularities" :key="g" :value="g">
          {{ capitalize(g) }}
        </option>
      </select>
      <label class="data-switch">
        <input v-model="defaultOnly" type="checkbox" role="switch" />
        <span class="track" aria-hidden="true"><span class="thumb" /></span>
        Default only
      </label>
      <span class="data-count">{{ filtered.length }} of {{ rows.length }}</span>
    </div>

    <div class="table-wrapper">
      <table class="table">
        <thead>
          <tr>
            <th>ID</th>
            <th>Enumeration</th>
            <th>Name</th>
            <th>Granularity</th>
            <th>Unit(s)</th>
            <th>Type(s)</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in filtered" :key="`${row.id}:${row.name}`">
            <td>
              <code>{{ row.id }}</code>
            </td>
            <td>
              <code>Parameter.{{ row.id.toUpperCase() }}</code>
            </td>
            <td class="text-nowrap">
              {{ row.name }}
            </td>
            <td>
              <span class="granularities">
                <span
                  v-for="g in row.granularities"
                  :key="g"
                  class="pill"
                  :class="{ 'is-default': row.defaults.includes(g) }"
                >
                  {{ capitalize(g) }}
                </span>
              </span>
            </td>
            <td class="text-nowrap">
              {{ row.units.join(', ') }}
            </td>
            <td>
              <code v-for="d in row.dtypes" :key="d" class="me-1">{{ d }}</code>
            </td>
          </tr>
          <tr v-if="!filtered.length">
            <td colspan="6" class="data-empty">No parameters match your filters.</td>
          </tr>
        </tbody>
      </table>
    </div>
    <p class="data-note">
      <span class="pill is-default">Highlighted</span> granularities indicate that the parameter is requested by
      default.
    </p>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import raw from '~/data/parameters.json';
import { parameterRows, granularities, capitalize, type RawParameter } from '@content/data.ts';
import { useQueryState } from './useQueryState';

const rows = parameterRows(raw as RawParameter[]);
const allGranularities = granularities(raw as RawParameter[]);

// Filters are synced to ?q, ?g and ?d so filtered views can be linked (e.g. /docs/parameters?g=daily&d=1)
const search = useQueryState('q', '');
const granularity = useQueryState('g', 'all');
const defaultOnlyRaw = useQueryState('d', '');
const defaultOnly = computed({
  get: () => defaultOnlyRaw.value === '1' || defaultOnlyRaw.value === 'true',
  set: (v: boolean) => (defaultOnlyRaw.value = v ? '1' : '')
});

const filtered = computed(() => {
  const s = search.value.trim().toLowerCase();
  return rows.filter((r) => {
    if (granularity.value !== 'all' && !r.granularities.includes(granularity.value)) return false;
    if (defaultOnly.value) {
      if (granularity.value === 'all' ? r.defaults.length === 0 : !r.defaults.includes(granularity.value)) return false;
    }
    return !s || r.name.toLowerCase().includes(s) || r.id.toLowerCase().includes(s);
  });
});
</script>

<style lang="scss" src="./data-table.scss"></style>
