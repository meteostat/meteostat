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
        <input v-model="search" type="search" placeholder="Search providers" aria-label="Search providers" />
      </label>
      <select v-model="granularity" class="data-select" aria-label="Filter by granularity">
        <option value="all">All granularities</option>
        <option v-for="g in allGranularities" :key="g" :value="g">
          {{ capitalize(g) }}
        </option>
      </select>
      <select v-model="parameter" class="data-select" aria-label="Filter by parameter">
        <option value="all">All parameters</option>
        <option v-for="p in allParameters" :key="p.value" :value="p.value">
          {{ p.label }}
        </option>
      </select>
      <span class="data-count">{{ filtered.length }} of {{ providers.length }}</span>
    </div>

    <div class="table-wrapper">
      <table class="table">
        <thead>
          <tr>
            <th>ID</th>
            <th>Enumeration</th>
            <th>Name</th>
            <th>Granularity</th>
            <th>Parameters</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in filtered" :key="p.id">
            <td>
              <code>{{ p.id }}</code>
            </td>
            <td>
              <span v-if="p.enumeration === null" class="text-muted">—</span>
              <code v-else>Provider.{{ p.id.toUpperCase() }}</code>
            </td>
            <td class="text-nowrap">
              {{ p.name }}
            </td>
            <td>
              <span class="pill">{{ capitalize(p.granularity) }}</span>
            </td>
            <td>
              <span class="param-list">
                <code
                  v-for="id in p.parameters"
                  :key="id"
                  :title="names.get(id)"
                  :class="{ match: id === parameter }"
                  >{{ id }}</code
                >
              </span>
            </td>
          </tr>
          <tr v-if="!filtered.length">
            <td colspan="5" class="data-empty">No providers match your filters.</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import rawProviders from '~/data/providers.json';
import rawParameters from '~/data/parameters.json';
import { granularities, capitalize, parameterNames, type RawParameter, type RawProvider } from '@content/data.ts';
import { useQueryState } from './useQueryState';

const providers = rawProviders as RawProvider[];
const names = parameterNames(rawParameters as RawParameter[]);
const allGranularities = granularities(providers);
const allParameters = [...new Set(providers.flatMap((p) => p.parameters))].map((id) => ({
  value: id,
  label: names.get(id) ?? id
}));

const search = useQueryState('q', '');
const granularity = useQueryState('g', 'all');
const parameter = useQueryState('p', 'all');

const filtered = computed(() => {
  const s = search.value.trim().toLowerCase();
  return providers.filter((p) => {
    if (granularity.value !== 'all' && p.granularity !== granularity.value) return false;
    if (parameter.value !== 'all' && !p.parameters.includes(parameter.value)) return false;
    return !s || p.name.toLowerCase().includes(s) || p.id.toLowerCase().includes(s);
  });
});
</script>

<style lang="scss" src="./data-table.scss"></style>
