<template>
  <figure class="chart-widget" :class="`chart-widget-${spec.type}`">
    <figcaption class="chart-widget-header">
      <span class="chart-widget-title" v-html="inline(spec.title)" />
      <span v-if="spec.caption" class="chart-widget-caption" v-html="inline(spec.caption)" />
    </figcaption>

    <div v-if="spec.type === 'heatmap'" class="chart-widget-heatmap">
      <table>
        <thead>
          <tr v-if="spec.columnGroups" class="chart-widget-groups">
            <th />
            <th v-for="group in spec.columnGroups" :key="group.name" :colspan="group.span" scope="colgroup">
              <span v-html="inline(group.name)" />
            </th>
          </tr>
          <tr>
            <th />
            <th v-for="(column, j) in spec.columns" :key="j" scope="col" v-html="inline(column)" />
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, i) in spec.categories" :key="row">
            <th scope="row" v-html="inline(row)" />
            <td v-for="(value, j) in spec.values![i]" :key="j" :style="cellStyle(value)" :title="cellTitle(i, j)">
              <span class="chart-widget-value">{{ formatValue(spec, value) }}</span>
              <span v-if="spec.notes?.[i]?.[j]" class="chart-widget-note">{{ spec.notes[i][j] }}</span>
            </td>
          </tr>
        </tbody>
      </table>
      <div class="chart-widget-scale" aria-hidden="true">
        <span>{{ formatValue(spec, -(spec.max ?? 10)) }} or less</span>
        <span class="chart-widget-ramp" :style="{ background: rampGradient }" />
        <span>{{ formatValue(spec, spec.max ?? 10) }} or more</span>
      </div>
    </div>

    <div v-else class="chart-widget-canvas" :style="{ height: `${height}px` }">
      <canvas ref="canvas" role="img" :aria-label="plainLabel(spec.title)" />
    </div>
  </figure>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import type { ChartSpec } from '@content/types.ts';
import { columnLabels, formatValue, plainLabel } from '@content/chart.ts';

const props = defineProps<{ spec: ChartSpec }>();
const spec = props.spec;

/* Categorical slots in fixed order (validated for CVD separation on white) */
const SERIES = ['#0678be', '#f47230', '#00b894', '#f2a600'];
const INK = '#0f1b2d';
const TEXT = '#5d6b7e';
const GRID = '#eef2f7';
const BASELINE = '#b8c2cf';

/* Diverging scale: blue (smaller errors) – gray – red (larger errors), interpolated in OKLab */
const BETTER = '#1b64be';
const NEUTRAL = '#efefef';
const WORSE = '#c8393a';

const escape = (s: string) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const inline = (s: string) => escape(s).replace(/`([^`]+)`/g, '<code>$1</code>');

type Lab = [number, number, number];
const toLinear = (c: number) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const toSrgb = (c: number) => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055);
function oklab(hex: string): Lab {
  const [r, g, b] = [1, 3, 5].map((i) => toLinear(parseInt(hex.slice(i, i + 2), 16) / 255));
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [
    0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s,
    1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
    0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s
  ];
}
function rgb([L, A, B]: Lab): string {
  const l = (L + 0.3963377774 * A + 0.2158037573 * B) ** 3;
  const m = (L - 0.1055613458 * A - 0.0638541728 * B) ** 3;
  const s = (L - 0.0894841775 * A - 1.291485548 * B) ** 3;
  const c = [
    4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
    -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s
  ].map((v) => Math.round(Math.min(1, Math.max(0, toSrgb(v))) * 255));
  return `rgb(${c.join(', ')})`;
}
const POLES = { better: oklab(BETTER), neutral: oklab(NEUTRAL), worse: oklab(WORSE) };
function diverging(t: number): Lab {
  const pole = t < 0 ? POLES.better : POLES.worse;
  const f = Math.min(1, Math.abs(t));
  return POLES.neutral.map((n, i) => n + (pole[i] - n) * f) as Lab;
}
const rampGradient = `linear-gradient(90deg, ${[-1, -0.5, 0, 0.5, 1].map((t) => rgb(diverging(t))).join(', ')})`;

function cellStyle(value: number | null) {
  if (value === null || value === undefined) return { background: '#fff', color: TEXT };
  const lab = diverging(value / (spec.max ?? 10));
  return { background: rgb(lab), color: lab[0] < 0.62 ? '#fff' : INK };
}

function cellTitle(i: number, j: number): string {
  const note = spec.notes?.[i]?.[j];
  const value = formatValue(spec, spec.values![i][j]);
  return `${plainLabel(spec.categories[i])} · ${plainLabel(columnLabels(spec)[j])}: ${value}${note ? ` (${note})` : ''}`;
}

/* Bar and line charts (Chart.js) */
const canvas = ref<HTMLCanvasElement>();
let chart: any;

const series = spec.series ?? [];
const height = computed(() => {
  if (spec.type === 'line') return 320;
  const perCategory = series.length > 1 ? series.length * 13 + 12 : 26;
  return Math.max(180, spec.categories.length * perCategory + (series.length > 1 ? 96 : 64));
});

// Whiskers for intervals (e.g. 95% CI) of bars
const whiskers = {
  id: 'whiskers',
  afterDatasetsDraw(c: any) {
    const ctx: CanvasRenderingContext2D = c.ctx;
    const x = c.scales.x;
    c.data.datasets.forEach((dataset: any, d: number) => {
      if (!dataset.low || !dataset.high || !c.isDatasetVisible(d)) return;
      c.getDatasetMeta(d).data.forEach((bar: any, i: number) => {
        const low = dataset.low[i];
        const high = dataset.high[i];
        if (low === null || high === null) return;
        const [x1, x2, y] = [x.getPixelForValue(low), x.getPixelForValue(high), bar.y];
        ctx.save();
        ctx.strokeStyle = INK;
        ctx.globalAlpha = 0.55;
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.moveTo(x1, y);
        ctx.lineTo(x2, y);
        ctx.moveTo(x1, y - 4);
        ctx.lineTo(x1, y + 4);
        ctx.moveTo(x2, y - 4);
        ctx.lineTo(x2, y + 4);
        ctx.stroke();
        ctx.restore();
      });
    });
  }
};

// The value at the tip of each bar (single series only: a number per bar)
const tipLabels = {
  id: 'tipLabels',
  afterDatasetsDraw(c: any) {
    if (c.data.datasets.length !== 1) return;
    const ctx: CanvasRenderingContext2D = c.ctx;
    const dataset = c.data.datasets[0];
    ctx.save();
    ctx.font = `500 12px ${getComputedStyle(c.canvas).fontFamily}`;
    ctx.fillStyle = INK;
    ctx.textBaseline = 'middle';
    c.getDatasetMeta(0).data.forEach((bar: any, i: number) => {
      const value = dataset.data[i];
      if (value === null) return;
      const end = dataset.high?.[i] !== undefined && dataset.high[i] !== null;
      const negative = value < 0;
      const edge = end ? c.scales.x.getPixelForValue(negative ? dataset.low[i] : dataset.high[i]) : bar.x;
      ctx.textAlign = negative ? 'right' : 'left';
      ctx.fillText(formatValue(spec, value), edge + (negative ? -8 : 8), bar.y);
    });
    ctx.restore();
  }
};

onMounted(async () => {
  if (spec.type === 'heatmap' || !canvas.value) return;
  const {
    Chart,
    BarController,
    BarElement,
    LineController,
    LineElement,
    PointElement,
    CategoryScale,
    LinearScale,
    Tooltip,
    Legend
  } = await import('chart.js');
  Chart.register(
    BarController,
    BarElement,
    LineController,
    LineElement,
    PointElement,
    CategoryScale,
    LinearScale,
    Tooltip,
    Legend
  );

  const font = { family: getComputedStyle(canvas.value).fontFamily, size: 12 };
  const values = series
    .flatMap((s) => [...s.values, ...(s.low ?? []), ...(s.high ?? [])])
    .filter((v): v is number => v !== null);
  const span = Math.max(...values.map(Math.abs), 1e-9);
  const ticks = {
    color: TEXT,
    font,
    callback: (v: number) => formatValue({ ...spec, decimals: Math.abs(v) < 10 && span < 10 ? spec.decimals : 0 }, v)
  };
  const tooltip = {
    backgroundColor: '#fff',
    borderColor: '#d2d9e3',
    borderWidth: 1,
    titleColor: INK,
    bodyColor: TEXT,
    titleFont: { ...font, weight: 600 },
    bodyFont: font,
    padding: 10,
    boxPadding: 4,
    usePointStyle: true,
    callbacks: {
      title: (items: any[]) => plainLabel(spec.categories[items[0].dataIndex]),
      label: (item: any) => {
        const s = series[item.datasetIndex];
        const i = item.dataIndex;
        const ci = s.low && s.high ? ` (95% CI ${formatValue(spec, s.low[i])} to ${formatValue(spec, s.high[i])})` : '';
        return ` ${s.name}: ${formatValue(spec, s.values[i])}${ci}`;
      }
    }
  };
  const legend = {
    display: series.length > 1,
    position: 'top',
    align: 'start',
    labels: {
      color: TEXT,
      font,
      usePointStyle: true,
      pointStyle: 'rectRounded',
      boxWidth: 10,
      boxHeight: 10,
      padding: 16
    }
  };

  if (spec.type === 'bar') {
    chart = new Chart(canvas.value, {
      type: 'bar',
      plugins: [whiskers, tipLabels],
      data: {
        labels: spec.categories.map(plainLabel),
        datasets: series.map((s, i) => ({
          label: s.name,
          data: s.values,
          low: s.low,
          high: s.high,
          backgroundColor: SERIES[i % SERIES.length],
          hoverBackgroundColor: SERIES[i % SERIES.length],
          borderRadius: 4,
          borderSkipped: 'start',
          maxBarThickness: series.length > 1 ? 11 : 16,
          categoryPercentage: 0.8,
          barPercentage: 0.9
        }))
      },
      options: {
        indexAxis: 'y',
        maintainAspectRatio: false,
        animation: false,
        layout: { padding: { right: series.length === 1 ? 48 : 8, left: series.length === 1 ? 48 : 0 } },
        interaction: { mode: 'index', axis: 'y', intersect: false },
        scales: {
          x: {
            // Include the whiskers, not just the bars
            // Start at zero if there are no negative values
            ...(Math.min(...values) < 0 ? { suggestedMin: Math.min(...values) - span * 0.04 } : { min: 0 }),
            suggestedMax: Math.max(0, ...values) + span * 0.04,
            border: { display: false },
            grid: {
              color: (c: any) => (c.tick?.value === 0 ? BASELINE : GRID),
              lineWidth: (c: any) => (c.tick?.value === 0 ? 1.5 : 1)
            },
            ticks,
            title: { display: !!spec.axis, text: spec.axis, color: TEXT, font }
          },
          y: { grid: { display: false }, border: { display: false }, ticks: { color: INK, font } }
        },
        plugins: { legend, tooltip }
      }
    } as any);
  } else {
    chart = new Chart(canvas.value, {
      type: 'line',
      data: {
        labels: spec.categories.map(plainLabel),
        datasets: series.map((s, i) => ({
          label: s.name,
          data: s.values,
          borderColor: SERIES[i % SERIES.length],
          backgroundColor: SERIES[i % SERIES.length],
          borderWidth: 2,
          pointRadius: 4,
          pointHoverRadius: 6,
          pointBorderColor: '#fff',
          pointBorderWidth: 2,
          tension: 0
        }))
      },
      options: {
        maintainAspectRatio: false,
        animation: false,
        interaction: { mode: 'index', intersect: false },
        scales: {
          x: { grid: { display: false }, border: { color: BASELINE }, ticks: { color: INK, font } },
          y: {
            border: { display: false },
            grid: { color: (c: any) => (c.tick?.value === 0 ? BASELINE : GRID) },
            ticks,
            title: { display: !!spec.axis, text: spec.axis, color: TEXT, font }
          }
        },
        plugins: { legend, tooltip }
      }
    } as any);
  }
});

onBeforeUnmount(() => chart?.destroy());
</script>

<style lang="scss">
@import '~/style/variables';

.chart-widget {
  margin: 0 0 1.75rem;
  padding: 1.1rem 1.25rem 0.75rem;
  border: 1px solid var(--ms-border);
  border-radius: var(--ms-radius-lg);
  background: #fff;
  box-shadow: var(--ms-shadow-sm);

  .chart-widget-header {
    display: flex;
    flex-direction: column;
    gap: 0.2rem;
    margin-bottom: 0.9rem;
  }

  .chart-widget-title {
    color: var(--ms-ink);
    font-size: 0.95rem;
    font-weight: 600;
  }

  .chart-widget-caption {
    color: var(--ms-muted);
    font-size: 0.825rem;
  }

  code {
    padding: 0.05rem 0.3rem;
    border-radius: 4px;
    background: var(--ms-surface-2);
    color: var(--ms-ink);
    font-size: 0.8em;
  }

  .chart-widget-canvas {
    position: relative;
    width: 100%;
  }

  .chart-widget-heatmap {
    overflow-x: auto;

    table {
      width: 100%;
      border-collapse: separate;
      border-spacing: 2px;
      font-size: 0.78rem;
      font-variant-numeric: tabular-nums;
    }

    .chart-widget-groups th {
      padding: 0 0.25rem 0.25rem;

      span {
        display: block;
        padding-bottom: 0.25rem;
        border-bottom: 1px solid var(--ms-border-strong);
        color: var(--ms-ink);
      }
    }

    thead th {
      padding: 0 0.25rem 0.35rem;
      color: var(--ms-muted);
      font-weight: 500;
      text-align: center;
      vertical-align: bottom;
      white-space: nowrap;
    }

    tbody th {
      padding: 0 0.75rem 0 0;
      color: var(--ms-ink);
      font-weight: 500;
      text-align: left;
      white-space: nowrap;
    }

    td {
      min-width: 3.6rem;
      height: 2.1rem;
      padding: 0.2rem 0.35rem;
      border-radius: 4px;
      text-align: center;
      line-height: 1.1;
      cursor: default;
      transition: box-shadow 0.1s;

      &:hover {
        box-shadow: inset 0 0 0 2px rgba(15, 27, 45, 0.45);
      }
    }

    .chart-widget-value {
      display: block;
      font-weight: 500;
    }

    .chart-widget-note {
      display: block;
      font-size: 0.68rem;
      opacity: 0.8;
    }
  }

  .chart-widget-scale {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: 0.5rem;
    margin-top: 0.6rem;
    color: var(--ms-muted);
    font-size: 0.72rem;

    .chart-widget-ramp {
      width: 140px;
      height: 8px;
      border-radius: 4px;
    }
  }
}
</style>
