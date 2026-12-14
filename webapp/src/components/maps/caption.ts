/** What a map image shows, in a half-transparent bar over the bottom of the map */
export interface MapCaption {
  /** Parameter and unit, e.g. "Temperature (°C)" */
  title: string;
  /** Dataset and time, e.g. "Hourly · Wed, 9 Dec 2026, 14:00 CET" */
  subtitle: string;
  /** Color scale: a gradient with ticks (position 0 … 1), or colored categories */
  legend:
    | { colors: string[]; ticks: Array<{ position: number; label: string }> }
    | { groups: Array<{ color: string; label: string }> };
}

// CSS pixels
const PADDING_X = 14;
const PADDING_Y = 10;
const GAP = 24;
const TITLE_SIZE = 14;
const SUBTITLE_SIZE = 12;
const LINE_GAP = 4;
const TEXT_HEIGHT = TITLE_SIZE + LINE_GAP + SUBTITLE_SIZE;
const LOGO_SIZE = 22;
const BRAND_SIZE = 16;
const BRAND_GAP = 6;
const ATTRIBUTION_SIZE = 10;
const ATTRIBUTION_GAP = 4;
const INK = '#0f1b2d';
const MUTED = '#5c6b7e';

// Color scale: its widest, and the narrowest between the text and the brand
const SCALE_WIDTH = 260;
const SCALE_MIN_WIDTH = 140;
const BAR_HEIGHT = 8;
const TICK_SIZE = 10;
const SWATCH = 10;
const GROUP_GAP = 10;
const GROUP_ROW = 16;

type Group = { color: string; label: string; width: number };

/** Rows of categories that fit the width */
function groupRows(groups: Group[], width: number): Group[][] {
  const rows: Group[][] = [[]];
  let used = 0;
  for (const group of groups) {
    if (rows[rows.length - 1].length && used + GROUP_GAP + group.width > width) {
      rows.push([]);
      used = 0;
    }
    const row = rows[rows.length - 1];
    used += (row.length ? GROUP_GAP : 0) + group.width;
    row.push(group);
  }
  return rows;
}

const rowWidth = (row: Group[]): number =>
  row.reduce((sum, group) => sum + group.width, 0) + GROUP_GAP * (row.length - 1);

/** Size of the color scale; categories in rows that fit `room` */
function measureScale(
  context: CanvasRenderingContext2D,
  legend: MapCaption['legend'],
  room: number,
  font: string
): { width: number; height: number; rows: Group[][] } {
  if (!('groups' in legend)) {
    return { width: Math.min(SCALE_WIDTH, room), height: BAR_HEIGHT + 3 + TICK_SIZE, rows: [] };
  }
  context.font = `${TICK_SIZE + 1}px ${font}`;
  const groups = legend.groups.map((group) => ({
    ...group,
    width: SWATCH + 4 + context.measureText(group.label).width
  }));
  const rows = groupRows(groups, room);
  return {
    width: Math.max(...rows.map(rowWidth)),
    height: rows.length * GROUP_ROW - (GROUP_ROW - SWATCH),
    rows
  };
}

/** Color scale with its top left corner at (left, top) */
function drawScale(
  context: CanvasRenderingContext2D,
  legend: MapCaption['legend'],
  size: { width: number; rows: Group[][] },
  left: number,
  top: number,
  font: string
) {
  if ('groups' in legend) {
    context.font = `${TICK_SIZE + 1}px ${font}`;
    context.textBaseline = 'middle';
    size.rows.forEach((row, index) => {
      // Each row centered
      let x = left + (size.width - rowWidth(row)) / 2;
      const y = top + index * GROUP_ROW;
      for (const group of row) {
        context.fillStyle = group.color;
        context.beginPath();
        context.roundRect(x, y, SWATCH, SWATCH, 2);
        context.fill();
        context.fillStyle = INK;
        context.fillText(group.label, x + SWATCH + 4, y + SWATCH / 2 + 1);
        x += group.width + GROUP_GAP;
      }
    });
    return;
  }

  const { colors, ticks } = legend;
  const gradient = context.createLinearGradient(left, 0, left + size.width, 0);
  colors.forEach((color, index) => gradient.addColorStop(index / Math.max(1, colors.length - 1), color));
  context.fillStyle = gradient;
  context.beginPath();
  context.roundRect(left, top, size.width, BAR_HEIGHT, 2);
  context.fill();

  context.font = `${TICK_SIZE}px ${font}`;
  context.textBaseline = 'top';
  context.fillStyle = INK;
  for (const tick of ticks) {
    // Centered on the tick, kept within the scale at both ends
    const x = left + size.width * tick.position;
    const labelWidth = context.measureText(tick.label).width;
    const labelLeft = Math.min(Math.max(x - labelWidth / 2, left), left + size.width - labelWidth);
    context.fillText(tick.label, labelLeft, top + BAR_HEIGHT + 3);
  }
}

/**
 * Draws a half-transparent bar over the bottom of the map image: title above subtitle (left), the
 * color scale (centered), the Meteostat logo and name with the attribution below (right). On
 * narrow images, the scale and then the attribution get rows of their own. `scale` is the
 * image's pixel ratio.
 */
export function addCaption(
  map: HTMLCanvasElement,
  caption: MapCaption,
  attribution: string,
  logo: HTMLImageElement,
  scale: number,
  font: string
): HTMLCanvasElement {
  const width = map.width / scale;
  const height = map.height / scale;
  const inner = width - 2 * PADDING_X;
  const context = map.getContext('2d');
  if (!context) throw new Error('The map could not be rendered');
  context.save();
  context.scale(scale, scale);

  // Layout
  context.font = `600 ${BRAND_SIZE}px ${font}`;
  const brandWidth = LOGO_SIZE + BRAND_GAP + context.measureText('Meteostat').width;
  context.font = `600 ${TITLE_SIZE}px ${font}`;
  let textWidth = context.measureText(caption.title).width;
  context.font = `${SUBTITLE_SIZE}px ${font}`;
  textWidth = Math.max(textWidth, context.measureText(caption.subtitle).width);
  context.font = `${ATTRIBUTION_SIZE}px ${font}`;
  const attributionWidth = context.measureText(attribution).width;
  const besideBrand = !attribution || textWidth + GAP + attributionWidth <= inner;
  const rightWidth = Math.max(brandWidth, besideBrand ? attributionWidth : 0);

  // Centered between the text and the brand, if it fits there
  const sideRoom = width / 2 - PADDING_X - Math.max(textWidth, rightWidth) - GAP;
  const inlineScale = measureScale(context, caption.legend, 2 * sideRoom, font);
  const inline =
    sideRoom > 0 &&
    inlineScale.width <= 2 * sideRoom &&
    inlineScale.width >= Math.min(SCALE_MIN_WIDTH, SCALE_WIDTH);
  const scaleSize = inline ? inlineScale : measureScale(context, caption.legend, inner, font);

  const brandHeight = besideBrand && attribution ? LOGO_SIZE + ATTRIBUTION_GAP + ATTRIBUTION_SIZE : LOGO_SIZE;
  const rowHeight = Math.max(TEXT_HEIGHT, brandHeight, inline ? scaleSize.height : 0);
  const scaleRow = inline ? 0 : 10 + scaleSize.height;
  const attributionRow = besideBrand ? 0 : 8 + ATTRIBUTION_SIZE;
  const barHeight = PADDING_Y + rowHeight + scaleRow + attributionRow + PADDING_Y;
  const top = height - barHeight;

  context.fillStyle = 'rgba(255, 255, 255, 0.75)';
  context.fillRect(0, top, width, barHeight);
  const middle = top + PADDING_Y + rowHeight / 2;

  // Title above subtitle
  const textMax = inner - brandWidth - GAP;
  const textTop = middle - TEXT_HEIGHT / 2;
  context.textBaseline = 'top';
  context.fillStyle = INK;
  context.font = `600 ${TITLE_SIZE}px ${font}`;
  context.fillText(caption.title, PADDING_X, textTop, textMax);
  context.fillStyle = MUTED;
  context.font = `${SUBTITLE_SIZE}px ${font}`;
  context.fillText(caption.subtitle, PADDING_X, textTop + TITLE_SIZE + LINE_GAP, textMax);

  // Color scale
  const scaleLeft = (width - scaleSize.width) / 2;
  const scaleTop = inline ? middle - scaleSize.height / 2 : top + PADDING_Y + rowHeight + 10;
  drawScale(context, caption.legend, scaleSize, scaleLeft, scaleTop, font);

  // Logo and name, the attribution below, right-aligned
  const brandTop = middle - brandHeight / 2;
  const brandLeft = width - PADDING_X - brandWidth;
  context.drawImage(logo, brandLeft, brandTop, LOGO_SIZE, LOGO_SIZE);
  context.fillStyle = '#212529';
  context.font = `600 ${BRAND_SIZE}px ${font}`;
  context.textBaseline = 'middle';
  context.fillText('Meteostat', brandLeft + LOGO_SIZE + BRAND_GAP, brandTop + LOGO_SIZE / 2 + 1);
  if (attribution) {
    context.fillStyle = MUTED;
    context.font = `${ATTRIBUTION_SIZE}px ${font}`;
    context.textAlign = 'right';
    context.textBaseline = 'top';
    const attributionTop = besideBrand ? brandTop + LOGO_SIZE + ATTRIBUTION_GAP : height - PADDING_Y - ATTRIBUTION_SIZE;
    context.fillText(attribution, width - PADDING_X, attributionTop, inner);
  }
  context.restore();
  return map;
}
