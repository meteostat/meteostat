import type { Chart, Plugin } from 'chart.js';

/** Hours per icon */
const STEPS = [1, 2, 3, 4, 6, 8, 12, 24, 48];

export interface IconRow {
  /** Pixels between two icons */
  spacing: number;
  /** Draws the icon of the rows `start` to `end` (exclusive) around the origin */
  draw: (ctx: CanvasRenderingContext2D, start: number, end: number) => void;
}

/**
 * Row of icons below the plot, like wind arrows. If there are too many hours, each one stands for
 * several. The labels of the time axis have to leave room (`padding`).
 */
export default {
  id: 'iconRow',

  afterDatasetsDraw(chart: Chart, _args: unknown, { spacing, draw }: Partial<IconRow>) {
    const points = chart.getDatasetMeta(0)?.data ?? [];
    if (!draw || !spacing || !points.length) return;
    const { ctx, chartArea } = chart;
    const width = (chartArea.right - chartArea.left) / points.length;
    const step = STEPS.find((hours) => hours * width >= spacing) ?? Math.ceil(spacing / width);

    for (let start = 0; start + step <= points.length; start += step) {
      ctx.save();
      ctx.translate((points[start].x + points[start + step - 1].x) / 2, chartArea.bottom + 17);
      draw(ctx, start, start + step);
      ctx.restore();
    }
  }
} as Plugin;
