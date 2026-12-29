/**
 * ```chart blocks: parsing, value formatting and the table view, shared by the
 * Vue widget in the browser and the static fallback HTML at build time.
 */
import type { ChartSpec } from './types.ts';

const TYPES = ['bar', 'line', 'heatmap'];

/** Parse and check the JSON of a ```chart block (throws a readable error) */
export function parseChart(source: string): ChartSpec {
  let spec: ChartSpec;
  try {
    spec = JSON.parse(source);
  } catch (e) {
    throw new Error(`Invalid JSON in chart block: ${(e as Error).message}`);
  }
  const fail = (message: string) => {
    throw new Error(`Chart "${spec.title ?? ''}": ${message}`);
  };
  if (!TYPES.includes(spec.type)) fail(`unknown type "${spec.type}"`);
  if (!spec.title) fail('missing title');
  if (!Array.isArray(spec.categories) || !spec.categories.length) fail('missing categories');
  const n = spec.categories.length;
  if (spec.type === 'heatmap') {
    if (!spec.columns?.length) fail('missing columns');
    if (spec.values?.length !== n || spec.values.some((r) => r.length !== spec.columns!.length))
      fail('values must have one row per category and one value per column');
    if (spec.columnGroups && spec.columnGroups.reduce((n, g) => n + g.span, 0) !== spec.columns!.length)
      fail('the spans of columnGroups must add up to the number of columns');
  } else {
    if (!spec.series?.length) fail('missing series');
    for (const s of spec.series!) {
      for (const key of ['values', 'low', 'high'] as const)
        if (s[key] && s[key]!.length !== n) fail(`${key} of "${s.name}" must have one value per category`);
    }
  }
  return spec;
}

/** Format a value of a chart, e.g. "+1.2%" or "−0.4 °C" */
export function formatValue(spec: ChartSpec, value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '–';
  const text = Math.abs(value).toFixed(spec.decimals ?? 1);
  const zero = Number(text) === 0;
  const sign = value < 0 && !zero ? '−' : spec.signed && value > 0 && !zero ? '+' : '';
  return `${sign}${text}${spec.unit ?? ''}`;
}

/** Labels may contain `code`: as plain text */
export const plainLabel = (label: string): string => label.replace(/`/g, '');

/** Column labels of a heatmap, with the name of their group, e.g. "`power`: 1" */
export function columnLabels(spec: ChartSpec): string[] {
  if (!spec.columnGroups) return spec.columns ?? [];
  const groups = spec.columnGroups.flatMap((g) => Array(g.span).fill(g.name) as string[]);
  return spec.columns!.map((c, i) => (groups[i] ? `${groups[i]}: ${c}` : c));
}

/** The rows of the table view: a header and one row per category */
export function tableRows(spec: ChartSpec): { header: string[]; rows: string[][] } {
  if (spec.type === 'heatmap') {
    return {
      header: ['', ...columnLabels(spec)],
      rows: spec.categories.map((c, i) => [
        c,
        ...spec.values![i].map((v, j) => {
          const note = spec.notes?.[i]?.[j];
          return note ? `${formatValue(spec, v)} (${note})` : formatValue(spec, v);
        })
      ])
    };
  }
  const header = [''];
  for (const s of spec.series!) {
    header.push(s.name);
    if (s.low && s.high) header.push(`${s.name}: 95% CI`);
  }
  const rows = spec.categories.map((c, i) => {
    const row = [c];
    for (const s of spec.series!) {
      row.push(formatValue(spec, s.values[i]));
      if (s.low && s.high) row.push(`${formatValue(spec, s.low[i])} to ${formatValue(spec, s.high[i])}`);
    }
    return row;
  });
  return { header, rows };
}
