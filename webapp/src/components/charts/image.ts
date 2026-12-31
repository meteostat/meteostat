/** Charts as images: with title, location, period and source, so that they explain themselves elsewhere */
import type { Stripe } from '~/utils/climate';

export interface ChartConfig {
  type: string;
  data: any;
  options?: any;
}

export interface ChartImage {
  title: string;
  /** E.g. location and period */
  subtitle: string;
  /** Providers and licenses */
  source: string;
  chart?: ChartConfig;
  stripes?: Stripe[];
  /** What a shaded background means */
  shaded?: { text: string; color: string };
}

/** The same size on every device, sharp enough for slides and print */
const WIDTH = 960;
const SCALE = 2.5;
const PADDING = 36;
const PLOT = { width: WIDTH - 2 * PADDING, height: 400 };
const LOGO_URL = '/assets/images/logo.svg';

const loadImage = (src: string): Promise<HTMLImageElement | null> =>
  new Promise((resolve) => {
    const image = new Image();
    image.onload = () => resolve(image);
    // The image is fine without the logo
    image.onerror = () => resolve(null);
    image.src = src;
  });

/** Lines of a text which fit into the width */
export function wrapText(text: string, width: number, measure: (text: string) => number): string[] {
  const lines: string[] = [];
  for (const word of text.split(' ')) {
    const last = lines.at(-1);
    if (last !== undefined && measure(`${last} ${word}`) <= width) lines[lines.length - 1] = `${last} ${word}`;
    else lines.push(word);
  }
  return lines;
}

/** The years below warming stripes, as positions from 0 to 1 */
export function stripeTicks(stripes: Stripe[]): Array<{ year: number; position: number; align: CanvasTextAlign }> {
  const count = stripes.length;
  if (!count) return [];
  const first = stripes[0].year;
  const last = first + count - 1;
  const step = [5, 10, 20, 50].find((s) => count / s <= 7) ?? 100;
  const at = (year: number) => (year - first + 0.5) / count;
  const inner = [];
  for (let year = Math.ceil(first / step) * step; year < last; year += step) {
    // Not too close to the labels at both ends
    if (at(year) > 0.15 && at(year) < 0.85) inner.push({ year, position: at(year), align: 'center' as const });
  }
  return [{ year: first, position: 0, align: 'start' }, ...inner, { year: last, position: 1, align: 'end' }];
}

/** Draw the chart again, at the size of the image */
function drawChart(Chart: any, { type, data, options }: ChartConfig): HTMLCanvasElement {
  const canvas = document.createElement('canvas');
  canvas.width = PLOT.width;
  canvas.height = PLOT.height;
  const chart = new Chart(canvas, {
    type,
    data,
    options: {
      ...options,
      animation: false,
      responsive: false,
      maintainAspectRatio: false,
      devicePixelRatio: SCALE,
      events: []
    }
  });
  // Destroying the chart clears its canvas
  const copy = document.createElement('canvas');
  copy.width = canvas.width;
  copy.height = canvas.height;
  copy.getContext('2d')!.drawImage(canvas, 0, 0);
  chart.destroy();
  return copy;
}

function drawStripes(ctx: CanvasRenderingContext2D, stripes: Stripe[], top: number, font: string) {
  const height = PLOT.height - 30;
  const edge = (i: number) => PADDING + Math.round((i / stripes.length) * PLOT.width * SCALE) / SCALE;
  stripes.forEach((stripe, i) => {
    ctx.fillStyle = stripe.color;
    ctx.fillRect(edge(i), top, edge(i + 1) - edge(i), height);
  });
  ctx.fillStyle = '#5d6b7e';
  ctx.font = `13px ${font}`;
  for (const { year, position, align } of stripeTicks(stripes)) {
    ctx.textAlign = align;
    ctx.fillText(String(year), PADDING + position * PLOT.width, top + height + 22);
  }
  ctx.textAlign = 'start';
}

export async function drawImage(Chart: any, image: ChartImage): Promise<Blob> {
  const logo = await loadImage(LOGO_URL);
  const font = getComputedStyle(document.body).fontFamily;
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d')!;
  const fonts = { title: `700 26px ${font}`, subtitle: `15px ${font}`, source: `12px ${font}` };
  const lines = (text: string, style: string, width: number) => {
    ctx.font = style;
    return wrapText(text, width, (part) => ctx.measureText(part).width);
  };
  const titles = lines(image.title, fonts.title, PLOT.width);
  const subtitles = lines(image.subtitle, fonts.subtitle, PLOT.width);
  const sources = lines(image.source, fonts.source, PLOT.width - 170);

  const top = PADDING + titles.length * 32 + subtitles.length * 21 + 20;
  const plotEnd = top + PLOT.height;
  const footer = plotEnd + (image.shaded ? 62 : 34);
  const height = footer + sources.length * 17 + PADDING - 18;
  // Changing the size resets the context
  canvas.width = WIDTH * SCALE;
  canvas.height = Math.round(height * SCALE);
  ctx.scale(SCALE, SCALE);
  ctx.fillStyle = '#fff';
  ctx.fillRect(0, 0, WIDTH, height);

  const write = (texts: string[], style: string, color: string, y: number, lineHeight: number) => {
    ctx.font = style;
    ctx.fillStyle = color;
    texts.forEach((text, i) => ctx.fillText(text, PADDING, y + i * lineHeight));
  };
  write(titles, fonts.title, '#0f1b2d', PADDING + 22, 32);
  write(subtitles, fonts.subtitle, '#5d6b7e', PADDING + titles.length * 32 + 14, 21);

  if (image.chart) ctx.drawImage(drawChart(Chart, image.chart), PADDING, top, PLOT.width, PLOT.height);
  else if (image.stripes) drawStripes(ctx, image.stripes, top, font);

  if (image.shaded) {
    ctx.fillStyle = image.shaded.color;
    ctx.fillRect(PADDING, plotEnd + 17, 22, 12);
    ctx.font = `13px ${font}`;
    ctx.fillStyle = '#5d6b7e';
    ctx.fillText(image.shaded.text, PADDING + 30, plotEnd + 28);
  }

  write(sources, fonts.source, '#8693a5', footer, 17);
  ctx.font = `600 14px ${font}`;
  ctx.fillStyle = '#0f1b2d';
  const site = 'meteostat.net';
  const left = WIDTH - PADDING - ctx.measureText(site).width;
  ctx.fillText(site, left, footer);
  if (logo) ctx.drawImage(logo, left - 27, footer - 15, 20, 20);

  return new Promise((resolve, reject) =>
    canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error('The image is empty'))), 'image/png')
  );
}
