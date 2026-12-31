/** Chart.js options and colours shared by the charts of station and place pages */
import { getDaysInMonth } from 'date-fns';
import { ColorScale, tempScale } from '~/utils/colorScale';
import { toCelsius } from '~/utils/units';

/** One colour per parameter in all charts */
export const COLORS = {
  temp: 'rgb(85,85,85)',
  tmin: 'rgb(51,122,183)',
  tmax: 'rgb(217,83,79)',
  prcp: 'rgb(91,192,222)',
  prcpDark: '#2a9db8',
  tsun: 'rgb(253,126,20)',
  pres: 'rgb(92,184,92)',
  normal: '#8693a5',
  warm: '#cb181d',
  cold: '#2171b5',
  warmLight: '#f4a48f',
  coldLight: '#9ecae1'
} as const;

/** Background of values which include model data */
export const MODEL_COLOR = 'rgba(124,77,204,0.1)';

export const withAlpha = (color: string, alpha: number): string => {
  const channels = color.startsWith('#')
    ? [1, 3, 5].map((i) => parseInt(color.slice(i, i + 2), 16))
    : (color.match(/\d+/g) ?? []).slice(0, 3);
  return `rgba(${[...channels, alpha].join(',')})`;
};

const scale = new ColorScale(tempScale, -10, 30, null);
/** Colour of a temperature, as in the maps and tables */
export const temperatureColor = (value: number, imperial = false): string =>
  scale.getColor(imperial ? toCelsius(value) : value) ?? COLORS.temp;

/** Icons of key figures; thermometers have the colour of their temperature, as in the charts */
export const KPI_ICONS = {
  prcp: { name: 'droplet', color: COLORS.prcp },
  tsun: { name: 'sun', color: COLORS.tsun },
  wind: { name: 'wind', color: COLORS.tmin },
  snow: { name: 'snowflake', color: '#6baed6' },
  climate: { name: 'globe', color: COLORS.cold }
};
export const temperatureIcon = (name: 'half' | 'high' | 'low', value: number, imperial: boolean) => ({
  name: `temperature-${name}`,
  color: temperatureColor(value, imperial)
});

/** Vertical gradient which gives each temperature of the y axis its colour */
export function temperatureGradient(chart: any, alpha = 1, imperial = false): string | CanvasGradient {
  const { ctx, chartArea, scales } = chart;
  if (!chartArea || !scales.y || !(chartArea.bottom > chartArea.top)) return COLORS.temp;
  const gradient = ctx.createLinearGradient(0, chartArea.bottom, 0, chartArea.top);
  for (let i = 0; i <= 12; i++) {
    const value = scales.y.min + ((scales.y.max - scales.y.min) * i) / 12;
    gradient.addColorStop(i / 12, withAlpha(temperatureColor(value, imperial), alpha));
  }
  return gradient;
}

/** Category axis (months, years) without grid lines */
export const categoryAxis = (options: Record<string, unknown> = {}) => ({
  type: 'category',
  title: { display: false },
  grid: { display: false },
  ...options,
  ticks: { maxRotation: 0, autoSkip: true, autoSkipPadding: 12, ...(options.ticks as object) }
});

/** Axis with twelve months: initials (`narrow`) where the short names would overlap */
export const monthAxis = (narrow: string[], options: Record<string, unknown> = {}) =>
  categoryAxis({
    ...options,
    ticks: {
      autoSkip: false,
      callback(this: any, value: number) {
        const labels: Array<string | string[]> = this.getLabels();
        const width = Math.max(...labels.map((label) => [label].flat()[0].length)) * 7;
        const label = labels[value];
        // Room per month, next to the value axis and with a gap
        if (width <= (this.chart.width - 62) / 12 - 4) return label;
        return Array.isArray(label) ? [narrow[value], ...label.slice(1)] : narrow[value];
      }
    }
  });

/**
 * Dataset with a flat marker per bar, e.g. the normal of each month: a line between them would suggest
 * values in between. A bit wider than the bar, without touching the next one.
 */
export function flatMarkers(label: string, values: Array<number | null>, max = Infinity) {
  const radius = ({ chart }: any) => Math.min(max, ((chart.width - 62) / values.length) * 0.42);
  return {
    type: 'line',
    label,
    data: values,
    // In front of the bars
    order: -1,
    showLine: false,
    borderColor: 'rgb(43,52,66)',
    backgroundColor: 'rgb(43,52,66)',
    pointStyle: 'line',
    pointRadius: radius,
    pointHoverRadius: radius,
    pointBorderWidth: 2
  };
}

/** Year axis with round years: 1950, 1960, … */
export const yearAxis = (years: number[]) =>
  categoryAxis({
    afterBuildTicks(axis: any) {
      const max = axis.chart.width < 520 ? 5 : 10;
      const step = [1, 2, 5, 10, 20, 25, 50].find((s) => years.filter((year) => year % s === 0).length <= max) ?? 100;
      axis.ticks = years.flatMap((year, value) => (year % step === 0 ? [{ value }] : []));
    },
    ticks: { autoSkip: false }
  });

/** Value axis: the unit is in the labels, a line marks zero */
export const valueAxis = (unit: string, options: Record<string, unknown> = {}) => ({
  title: { display: false },
  border: { display: false },
  ...options,
  grid: {
    color: (ctx: any) => (ctx.tick?.value === 0 && ctx.chart.scales[ctx.scale?.id]?.min < 0 ? '#a9b4c2' : '#e9edf3')
  },
  ticks: {
    maxTicksLimit: 6,
    callback(this: any, value: number, index: number, ticks: unknown[]) {
      const text = this.getLabelForValue(value).replace('-', '−');
      return index === ticks.length - 1 ? `${text} ${unit}` : text;
    },
    ...(options.ticks as object)
  }
});

/** Tooltip which lists prepared lines instead of the raw values; empty lines are left out */
export const tooltip = (title: (index: number) => string, lines: (index: number) => Array<string | null>) => ({
  mode: 'index',
  intersect: false,
  displayColors: false,
  // One item is enough: its label holds all lines
  filter: (_: unknown, position: number) => position === 0,
  callbacks: {
    title: (items: any[]) => (items.length ? title(items[0].dataIndex) : ''),
    label: (item: any) => lines(item.dataIndex).filter((line): line is string => line !== null)
  }
});

export const INTERACTION = { mode: 'index', intersect: false } as const;

/** `afterFit` of a value axis: plots above each other start at the same position, so that their months line up */
export const alignAxis = (axis: { width: number }) => {
  axis.width = 62;
};

/**
 * Climate normal of a day (YYYY-MM-DD), interpolated between the middles of the months, so that
 * it doesn't jump at the end of a month
 */
export function dailyNormal(normals: Array<number | null>, date: string): number | null {
  const [year, month, day] = date.split('-').map(Number);
  const days = getDaysInMonth(new Date(year, month - 1, 1));
  const position = (day - 0.5) / days - 0.5;
  const own = normals[month - 1];
  const other = normals[(month - 1 + (position < 0 ? 11 : 1)) % 12];
  if (own === null || other === null || own === undefined || other === undefined) return null;
  return own + (other - own) * Math.abs(position);
}
