import type { Chart, Plugin } from 'chart.js';

export interface Bands {
  /** Rows with a coloured background */
  rows: boolean[];
  color: string;
}

function draw(chart: Chart, { rows, color }: Partial<Bands>) {
  if (!rows?.length || !color) return;
  const { ctx, chartArea } = chart;
  const width = (chartArea.right - chartArea.left) / rows.length;
  ctx.save();
  ctx.fillStyle = color;
  // Neighbours are one area: no seams between them
  for (let start = 0; start < rows.length; start++) {
    if (!rows[start]) continue;
    let end = start + 1;
    while (rows[end]) end++;
    ctx.fillRect(chartArea.left + start * width, chartArea.top, (end - start) * width, chartArea.height);
    start = end;
  }
  ctx.restore();
}

const hasBars = (chart: Chart) => (chart.config as { type?: string }).type === 'bar';

/**
 * Coloured background for some of the rows, e.g. those with model data: behind lines, but on top of
 * bars, which could cover it completely
 */
export default {
  id: 'bands',

  beforeDatasetsDraw(chart: Chart, _args: unknown, options: Partial<Bands>) {
    if (!hasBars(chart)) draw(chart, options);
  },

  afterDatasetsDraw(chart: Chart, _args: unknown, options: Partial<Bands>) {
    if (hasBars(chart)) draw(chart, options);
  }
} as Plugin;
