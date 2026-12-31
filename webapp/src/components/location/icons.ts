/** Icons drawn into charts (IconRow.plugin.ts) */
import { ref } from 'vue';
import '~/style/weather-icons/css/weather-icons-meteostat.css';
import type { IconRow } from '~/components/charts/IconRow.plugin';
import { commonCondition, conditionGroup, conditionIcon } from '~/utils/conditions';
import { commonDirection } from './history';

/** Arrows which point to where the wind blows, as in tables and maps: the most common direction */
export const windArrows = (directions: Array<number | null>, speeds: Array<number | null>, color: string): IconRow => ({
  spacing: 26,
  draw(ctx, start, end) {
    const direction = commonDirection(directions.slice(start, end), speeds.slice(start, end));
    if (direction === null) return;
    // Directions are where the wind comes from
    ctx.rotate(((direction + 180) * Math.PI) / 180);
    ctx.beginPath();
    ctx.moveTo(0, -7);
    ctx.lineTo(5, 6);
    ctx.lineTo(0, 3);
    ctx.lineTo(-5, 6);
    ctx.closePath();
    ctx.fillStyle = color;
    ctx.fill();
  }
});

const FONT = '16px weathericons';
/** The icon font is loaded: a canvas doesn't wait for it, so the chart has to be drawn again */
export const iconsReady = ref(false);
export async function loadIcons(): Promise<void> {
  if (iconsReady.value) return;
  await document.fonts.load(FONT, '\uf00d').catch(() => []);
  iconsReady.value = document.fonts.check(FONT, '\uf00d');
}

/** Character of an icon in the font, from its CSS class */
const glyphs = new Map<string, string>();
function glyph(icon: string): string {
  if (!glyphs.has(icon)) {
    const element = document.createElement('i');
    element.className = `wi wi-${icon}`;
    document.body.append(element);
    glyphs.set(icon, getComputedStyle(element, '::before').content.replace(/["']/g, ''));
    element.remove();
  }
  return glyphs.get(icon)!;
}

/** Weather icons in the colours of the maps: the most common condition */
export const weatherIcons = (codes: Array<number | null>): IconRow => ({
  spacing: 34,
  draw(ctx, start, end) {
    const code = commonCondition(codes.slice(start, end));
    if (code === null) return;
    ctx.font = FONT;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = conditionGroup(code)?.color ?? '#8693a5';
    ctx.fillText(glyph(conditionIcon(code)), 0, 0);
  }
});
