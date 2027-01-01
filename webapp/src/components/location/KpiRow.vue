<template>
  <div class="kpis" :style="{ '--full': full, '--wide': wide, '--medium': medium, '--small': small }">
    <dl>
      <div v-for="item in items" :key="item.label" :class="['kpi', { minor: !essential.has(item) }]">
        <dt>
          <icon v-if="item.icon" :icon="['fas', item.icon.name]" :style="{ color: item.icon.color }" fixed-width />
          {{ item.label }}
        </dt>
        <dd class="kpi-value">{{ item.value }}</dd>
        <dd v-if="item.note" class="kpi-note">{{ item.note }}</dd>
      </div>
    </dl>
  </div>
</template>

<script lang="ts">
export interface Kpi {
  label: string;
  value: string;
  /** Tells at a glance what it's about */
  icon?: { name: string; color: string };
  /** Comparison or explanation */
  note?: string | null;
  /** Left out on phones */
  minor?: boolean;
}
</script>

<script setup lang="ts">
import { computed } from 'vue';

/** Key figures in a row, separated by thin rulers; they wrap into even rows */
const props = defineProps<{ items: Kpi[] }>();

const count = computed(() => props.items.length);
/** Phones: without the minor figures, unless there are hardly any others */
const essential = computed(() => {
  const major = props.items.filter((item) => !item.minor);
  const others = props.items.filter((item) => item.minor);
  return new Set([...major, ...others.slice(0, Math.max(0, 2 - major.length))]);
});
const small = computed(() => (essential.value.size > 3 ? 2 : essential.value.size));
/** Up to six fit in a row on large screens */
const full = computed(() => (count.value <= 6 ? count.value : 4));
const wide = computed(() => (count.value <= 5 ? count.value : count.value === 6 ? 3 : 4));
const medium = computed(() => (count.value <= 4 ? count.value : count.value % 4 === 0 ? 4 : 3));
</script>

<style lang="scss" scoped>
.kpis {
  --gap: 1.25rem;
  --row-gap: 1.75rem;
  container-type: inline-size;
  // Hides the ruler left of the first column, whatever the number of columns
  overflow: hidden;
}

dl {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  margin: calc(-1 * var(--row-gap)) 0 0 calc(-1 * var(--gap) - 1px);

  @container (min-width: 540px) {
    grid-template-columns: repeat(var(--medium), minmax(0, 1fr));
  }

  @container (min-width: 720px) {
    grid-template-columns: repeat(var(--wide), minmax(0, 1fr));
  }

  @container (min-width: 1000px) {
    grid-template-columns: repeat(var(--full), minmax(0, 1fr));
  }
}

.kpi {
  // Label, value and note are aligned with those next to them, even if a label wraps
  display: grid;
  grid-template-rows: subgrid;
  grid-row: span 3;
  align-content: start;
  min-width: 0;
  margin-top: var(--row-gap);
  padding: 0 0.5rem 0 var(--gap);
  border-left: 1px solid var(--ms-border);
}

dt {
  align-self: end;
  hyphens: auto;
  overflow-wrap: anywhere;
  color: var(--ms-muted);
  font-size: 0.8rem;
  font-weight: 500;
  line-height: 1.4;

  svg {
    margin-right: 0.2rem;
    font-size: 0.95rem;
  }
}

dd {
  margin: 0;
}

.kpi-value {
  margin-top: 0.35rem;
  color: var(--ms-ink);
  font-size: 1.5rem;
  font-weight: 600;
  letter-spacing: -0.025em;
  line-height: 1.3;
  overflow-wrap: break-word;
}

.kpi-note {
  margin-top: 0.25rem;
  color: var(--ms-muted);
  font-size: 0.8rem;
  line-height: 1.4;
}

@media (max-width: 575.98px) {
  .kpis {
    --gap: 0.75rem;
    --row-gap: 1.25rem;
  }

  dl {
    grid-template-columns: repeat(var(--small), minmax(0, 1fr));
  }

  .kpi {
    padding-right: 0.25rem;
  }

  .minor {
    display: none;
  }

  dt {
    align-self: start;
    font-size: 0.75rem;

    // Above the label, which has little room
    svg {
      display: block;
      margin: 0 0 0.3rem -0.1rem;
    }
  }

  .kpi-value {
    margin-top: 0.2rem;
    font-size: 1.2rem;
  }

  .kpi-note {
    margin-top: 0.1rem;
    font-size: 0.72rem;
  }
}
</style>
