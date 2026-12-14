/**
 * Map modes and the parameters they show.
 *
 * Values are always stored in metric units (as in the data files); colors are picked from the
 * metric value and only the labels are converted for imperial units.
 */
import { tempScale, prcpScale, wspdScale, presScale, buildScale, ColorScale } from '~/utils/colorScale';
import { CONDITION_GROUPS, conditionGroup } from '~/utils/conditions';

/** Data sets the map can show */
export type MapMode = 'observations' | 'hourly' | 'daily' | 'monthly' | 'normals';

/** Scales: per mode, and for the annual normals (totals of a year) */
export type ScaleKey = MapMode | 'annual';

export interface MapModeDefinition {
  id: MapMode;
  /** FontAwesome icon (registered in app.ts) */
  icon: string;
  /** Shown but disabled until the time-chunked bulk files are available */
  available: boolean;
  /** Available, but still in development or limited (e.g. recent years only) */
  beta?: boolean;
}

export const MAP_MODES: MapModeDefinition[] = [
  { id: 'observations', icon: 'tower-broadcast', available: true, beta: true },
  { id: 'hourly', icon: 'clock', available: true, beta: true },
  { id: 'daily', icon: 'calendar-day', available: true, beta: true },
  { id: 'monthly', icon: 'calendar-days', available: true, beta: true },
  { id: 'normals', icon: 'chart-line', available: true, beta: true }
];

/** Parameter columns of observations.parquet the map reads */
export const OBSERVATION_COLUMNS = [
  'temp',
  'rhum',
  'prcp',
  'snwd',
  'wdir',
  'wspd',
  'wpgt',
  'pres',
  'cldc',
  'tsun',
  'coco'
] as const;
export type ObservationColumn = (typeof OBSERVATION_COLUMNS)[number];

/** Parameter columns of the daily bulk files the map reads */
export const DAILY_COLUMNS = [
  'temp',
  'tmin',
  'tmax',
  'rhum',
  'prcp',
  'snwd',
  'wspd',
  'wpgt',
  'pres',
  'cldc',
  'tsun'
] as const;

/** Parameter columns of the monthly bulk file the map reads */
export const MONTHLY_COLUMNS = ['temp', 'tmin', 'tmax', 'txmn', 'txmx', 'prcp', 'pres', 'tsun'] as const;

/** Columns of the monthly bulk file the normals are computed for (normals.ts) */
export const NORMALS_COLUMNS = ['temp', 'prcp', 'pres', 'tsun'] as const;

/** Columns computed from the monthly data and their normals (normals.ts) */
export const ANOMALY_COLUMNS = ['tanm', 'panm'] as const;

/** Columns of any data set the map reads or computes */
export type MapColumn =
  | ObservationColumn
  | (typeof DAILY_COLUMNS)[number]
  | (typeof MONTHLY_COLUMNS)[number]
  | (typeof ANOMALY_COLUMNS)[number];

export type UnitSystem = 'metric' | 'imperial';

export interface MapParameter {
  id: MapColumn;
  /** FontAwesome icon (registered in app.ts) */
  icon: string;
  /** Modes that provide this parameter */
  modes: MapMode[];
  /** Metric value range the color scale spans (values outside are clamped) */
  min: number;
  max: number;
  colors: string[];
  /** Color of exactly zero (e.g. no precipitation) */
  zero?: string;
  /** Legend ticks (metric) */
  ticks: number[];
  /** Unit label per unit system */
  unit: Record<UnitSystem, string>;
  /** Metric → imperial */
  imperial?: (value: number) => number;
  /** Stored value → shown value in both unit systems, e.g. minutes → hours (before `imperial`) */
  display?: (value: number) => number;
  /** Decimal places per unit system */
  digits: Record<UnitSystem, number>;
  /** Decimal places in the station details, if more than on the map */
  detailDigits?: Record<UnitSystem, number>;
  /** Show a plus sign for positive values (deviations, e.g. "+1.2") */
  signed?: boolean;
  /** Computed relative to a reference period (anomalies) */
  anomaly?: boolean;
  /** Show the wind direction (wdir) on single stations */
  direction?: boolean;
  /**
   * Values are codes (weather condition): colored by group, shown as icons, and clusters
   * show their most common group instead of an average
   */
  categorical?: boolean;
  /**
   * Different scale per mode, e.g. for daily totals (and their unit, e.g. hours instead of
   * minutes), and for the annual normals
   */
  scales?: Partial<
    Record<
      ScaleKey,
      Pick<MapParameter, 'min' | 'max' | 'ticks'> & Partial<Pick<MapParameter, 'unit' | 'digits' | 'display'>>
    >
  >;
}

const humidityScale = buildScale(['#d7a557', '#efe3a1', '#9ccfc0', '#51aed4', '#4d6fb7', '#6a4fa3']);
const snowScale = buildScale(['#cfe3f2', '#7fb3e0', '#4d6fb7', '#7b52b5', '#9b50ba']);
const cloudScale = buildScale(['#51aed4', '#9fc9df', '#c9d2dc', '#99a3ae', '#5d6b7e'], 9);
const sunScale = buildScale(['#f3eccb', '#f7dc6f', '#f7c948', '#f29f1d', '#e07b00']);
// Diverging: an odd number of colors, so that zero (normal) gets the neutral middle one
const tempAnomalyScale = buildScale(['#4d6fb7', '#51aed4', '#eef0f2', '#e27a50', '#8c1c56']);
const prcpAnomalyScale = buildScale(['#8c510a', '#d8b365', '#eef0f2', '#51aed4', '#4d6fb7']);

const both = (unit: string): Record<UnitSystem, string> => ({ metric: unit, imperial: unit });

/** Monthly totals (also their normals): precipitation 0–200 mm, sunshine 0–400 h */
const monthlyPrcp = { min: 0, max: 200, ticks: [0, 50, 100, 150, 200], digits: { metric: 0, imperial: 1 } };
const monthlyTsun = {
  min: 0,
  max: 24000,
  ticks: [0, 6000, 12000, 18000, 24000],
  unit: both('h'),
  digits: { metric: 0, imperial: 0 },
  display: (minutes: number) => minutes / 60
};

export const MAP_PARAMETERS: MapParameter[] = [
  {
    id: 'temp',
    icon: 'temperature-half',
    modes: ['observations', 'hourly', 'daily', 'monthly', 'normals'],
    min: -30,
    max: 40,
    colors: tempScale,
    ticks: [-30, -15, 0, 15, 30],
    unit: { metric: '°C', imperial: '°F' },
    imperial: (v) => (v * 9) / 5 + 32,
    digits: { metric: 0, imperial: 0 },
    detailDigits: { metric: 1, imperial: 1 }
  },
  {
    id: 'tmin',
    icon: 'temperature-low',
    modes: ['daily', 'monthly'],
    min: -30,
    max: 40,
    colors: tempScale,
    ticks: [-30, -15, 0, 15, 30],
    unit: { metric: '°C', imperial: '°F' },
    imperial: (v) => (v * 9) / 5 + 32,
    digits: { metric: 0, imperial: 0 },
    detailDigits: { metric: 1, imperial: 1 }
  },
  {
    id: 'tmax',
    icon: 'temperature-high',
    modes: ['daily', 'monthly'],
    min: -30,
    max: 40,
    colors: tempScale,
    ticks: [-30, -15, 0, 15, 30],
    unit: { metric: '°C', imperial: '°F' },
    imperial: (v) => (v * 9) / 5 + 32,
    digits: { metric: 0, imperial: 0 },
    detailDigits: { metric: 1, imperial: 1 }
  },
  {
    // Lowest temperature of the month
    id: 'txmn',
    icon: 'temperature-arrow-down',
    modes: ['monthly'],
    min: -30,
    max: 40,
    colors: tempScale,
    ticks: [-30, -15, 0, 15, 30],
    unit: { metric: '°C', imperial: '°F' },
    imperial: (v) => (v * 9) / 5 + 32,
    digits: { metric: 0, imperial: 0 },
    detailDigits: { metric: 1, imperial: 1 }
  },
  {
    // Highest temperature of the month
    id: 'txmx',
    icon: 'temperature-arrow-up',
    modes: ['monthly'],
    min: -30,
    max: 40,
    colors: tempScale,
    ticks: [-30, -15, 0, 15, 30],
    unit: { metric: '°C', imperial: '°F' },
    imperial: (v) => (v * 9) / 5 + 32,
    digits: { metric: 0, imperial: 0 },
    detailDigits: { metric: 1, imperial: 1 }
  },
  {
    // Deviation of the monthly mean temperature from the normal (normals.ts)
    id: 'tanm',
    icon: 'temperature-half',
    modes: ['monthly'],
    min: -5,
    max: 5,
    colors: tempAnomalyScale,
    ticks: [-5, -2.5, 0, 2.5, 5],
    // A difference: no offset in °F
    unit: { metric: '°C', imperial: '°F' },
    imperial: (v) => (v * 9) / 5,
    digits: { metric: 1, imperial: 1 },
    signed: true,
    anomaly: true
  },
  {
    id: 'rhum',
    icon: 'droplet',
    modes: ['observations', 'hourly', 'daily'],
    min: 0,
    max: 100,
    colors: humidityScale,
    ticks: [0, 25, 50, 75, 100],
    unit: both('%'),
    digits: { metric: 0, imperial: 0 }
  },
  {
    id: 'prcp',
    icon: 'cloud-rain',
    modes: ['observations', 'hourly', 'daily', 'monthly', 'normals'],
    min: 0,
    max: 10,
    colors: prcpScale,
    zero: '#dee2e6',
    ticks: [0, 2.5, 5, 7.5, 10],
    unit: { metric: 'mm', imperial: 'in' },
    imperial: (v) => v / 25.4,
    digits: { metric: 1, imperial: 2 },
    // Daily and monthly totals are much larger than hourly ones
    scales: {
      daily: { min: 0, max: 40, ticks: [0, 10, 20, 30, 40] },
      monthly: monthlyPrcp,
      normals: monthlyPrcp,
      annual: { min: 0, max: 3000, ticks: [0, 750, 1500, 2250, 3000], digits: { metric: 0, imperial: 0 } }
    }
  },
  {
    // Deviation of the monthly precipitation from the normal, in percent (normals.ts)
    id: 'panm',
    icon: 'cloud-rain',
    modes: ['monthly'],
    min: -100,
    max: 100,
    colors: prcpAnomalyScale,
    ticks: [-100, -50, 0, 50, 100],
    unit: both('%'),
    digits: { metric: 0, imperial: 0 },
    signed: true,
    anomaly: true
  },
  {
    id: 'snwd',
    icon: 'snowflake',
    modes: ['observations', 'hourly', 'daily'],
    min: 0,
    max: 100,
    colors: snowScale,
    zero: '#dee2e6',
    ticks: [0, 25, 50, 75, 100],
    unit: { metric: 'cm', imperial: 'in' },
    imperial: (v) => v / 2.54,
    digits: { metric: 0, imperial: 0 }
  },
  {
    id: 'wspd',
    icon: 'wind',
    modes: ['observations', 'hourly', 'daily'],
    min: 0,
    max: 80,
    colors: wspdScale,
    ticks: [0, 20, 40, 60, 80],
    unit: { metric: 'km/h', imperial: 'mph' },
    imperial: (v) => v * 0.6214,
    digits: { metric: 0, imperial: 0 },
    detailDigits: { metric: 1, imperial: 1 },
    direction: true
  },
  {
    id: 'wpgt',
    icon: 'wind',
    modes: ['observations', 'hourly', 'daily'],
    min: 0,
    max: 120,
    colors: wspdScale,
    ticks: [0, 30, 60, 90, 120],
    unit: { metric: 'km/h', imperial: 'mph' },
    imperial: (v) => v * 0.6214,
    digits: { metric: 0, imperial: 0 },
    detailDigits: { metric: 1, imperial: 1 },
    direction: true
  },
  {
    id: 'pres',
    icon: 'gauge-high',
    modes: ['observations', 'hourly', 'daily', 'monthly', 'normals'],
    min: 970,
    max: 1050,
    colors: presScale,
    ticks: [970, 990, 1010, 1030, 1050],
    unit: both('hPa'),
    digits: { metric: 0, imperial: 0 }
  },
  {
    id: 'cldc',
    icon: 'cloud',
    modes: ['observations', 'hourly', 'daily'],
    min: 0,
    max: 8,
    colors: cloudScale,
    ticks: [0, 2, 4, 6, 8],
    unit: both('okta'),
    digits: { metric: 0, imperial: 0 }
  },
  {
    // Minutes of sunshine per hour (observations, hourly data), day (daily data) or month (monthly data)
    id: 'tsun',
    icon: 'sun',
    modes: ['observations', 'hourly', 'daily', 'monthly', 'normals'],
    min: 0,
    max: 60,
    colors: sunScale,
    zero: '#dee2e6',
    ticks: [0, 15, 30, 45, 60],
    unit: both('min'),
    digits: { metric: 0, imperial: 0 },
    // Daily sums: shown in hours, the scale spans 0–12 h
    scales: {
      daily: {
        min: 0,
        max: 720,
        ticks: [0, 180, 360, 540, 720],
        unit: both('h'),
        digits: { metric: 1, imperial: 1 },
        display: (minutes) => minutes / 60
      },
      // Monthly sums (and their normals): shown in hours, the scale spans 0–400 h
      monthly: monthlyTsun,
      normals: monthlyTsun,
      // Annual sums: 0–4000 h
      annual: {
        min: 0,
        max: 240000,
        ticks: [0, 60000, 120000, 180000, 240000],
        unit: both('h'),
        digits: { metric: 0, imperial: 0 },
        display: (minutes) => minutes / 60
      }
    }
  },
  {
    id: 'coco',
    icon: 'cloud-bolt',
    modes: ['observations', 'hourly'],
    categorical: true,
    // Codes 1–27; colors and legend come from CONDITION_GROUPS
    min: 1,
    max: 27,
    colors: CONDITION_GROUPS.map((group) => group.color),
    ticks: [],
    unit: both(''),
    digits: { metric: 0, imperial: 0 }
  }
];

export const DEFAULT_PARAMETER = 'temp';

/**
 * Station density levels, from fewer to more stations: the cluster radius in pixels.
 * Small radii show more single stations (and more markers to draw when zoomed out).
 */
export const MAP_DENSITIES = [100, 80, 60, 40, 20];
export const DEFAULT_DENSITY = 2;

/** Cluster radius of a density level (invalid levels → default) */
export const clusterRadius = (level: unknown): number =>
  MAP_DENSITIES[typeof level === 'number' && Number.isInteger(level) ? level : DEFAULT_DENSITY] ??
  MAP_DENSITIES[DEFAULT_DENSITY];

/** A parameter with the scale of a mode (or the annual normals) */
const withScale = (parameter: MapParameter, key?: ScaleKey): MapParameter => {
  const scale = key && parameter.scales?.[key];
  return scale ? { ...parameter, ...scale } : parameter;
};

/** Parameters of a mode, with the mode's scales (or another one's, e.g. the annual normals) */
export const parametersFor = (mode: MapMode, scale: ScaleKey = mode): MapParameter[] =>
  MAP_PARAMETERS.filter((p) => p.modes.includes(mode)).map((p) => withScale(p, scale));

/** A parameter by id, with the scale of a mode (or the annual normals) if given */
export function findParameter(id: unknown, scale?: ScaleKey): MapParameter | undefined {
  const parameter = MAP_PARAMETERS.find((p) => p.id === id);
  return parameter && withScale(parameter, scale);
}

const scales = new Map<string, ColorScale>();

/** Color of a metric value */
export function colorOf(parameter: MapParameter, value: number): string {
  if (parameter.categorical) return conditionGroup(Math.round(value))?.color ?? '#adb5bd';
  // Per range: a parameter can have a different scale per mode
  const key = `${parameter.id}:${parameter.min}:${parameter.max}`;
  let scale = scales.get(key);
  if (!scale) {
    scale = new ColorScale(parameter.colors, parameter.min, parameter.max, parameter.zero ?? null);
    scales.set(key, scale);
  }
  // A (cluster) value that is shown as zero gets the zero color, too
  const rounded = Number(value.toFixed(parameter.digits.metric));
  return scale.getColor(parameter.zero && rounded === 0 ? 0 : value) as string;
}

/** Stored (metric) value → value as shown in the given unit system */
export function convert(parameter: MapParameter, value: number, units: UnitSystem): number {
  const shown = parameter.display ? parameter.display(value) : value;
  return units === 'imperial' && parameter.imperial ? parameter.imperial(shown) : shown;
}

/**
 * Metric value → label without unit, e.g. "12" or "0.4"
 * @param digits Decimal places instead of the parameter's (e.g. its detailDigits)
 */
export function formatValue(
  parameter: MapParameter,
  value: number,
  units: UnitSystem,
  locale?: string,
  digits = parameter.digits[units]
): string {
  const converted = convert(parameter, value, units);
  // Avoid "-0"
  const rounded = Number(converted.toFixed(digits)) || 0;
  return rounded.toLocaleString(locale, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
    signDisplay: parameter.signed ? 'exceptZero' : 'auto'
  });
}

/** Ticks of the color scale: position on it (0 … 1) and label without unit, e.g. "2.5" */
export function legendTicks(
  parameter: MapParameter,
  units: UnitSystem,
  locale?: string
): Array<{ value: number; position: number; label: string }> {
  const { min, max, ticks } = parameter;
  // At least one decimal place for ticks like 2.5 mm, but no trailing zeros
  const digits = Math.max(1, parameter.digits[units]);
  return ticks.map((value) => ({
    value,
    position: (value - min) / (max - min),
    label: (Number(convert(parameter, value, units).toFixed(digits)) || 0).toLocaleString(locale, {
      signDisplay: parameter.signed ? 'exceptZero' : 'auto'
    })
  }));
}

/** Black or white text, whichever reads better on the background */
export function textColorOn(hex: string): string {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  return luminance > 0.6 ? '#0f1b2d' : '#ffffff';
}
