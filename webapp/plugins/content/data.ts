/**
 * Parameters/providers tables (src/data/*.json). Framework-free: used by the
 * Vue widgets in the browser and by the static fallback HTML at build time.
 */

export interface RawParameter {
  id: string;
  name: string;
  granularity: string;
  unit?: string | null;
  dtype: string;
  default?: boolean;
}

export interface RawProvider {
  id: string;
  name: string;
  granularity: string;
  parameters: string[];
  enumeration?: string | null;
}

export interface ParameterRow {
  id: string;
  name: string;
  granularities: string[];
  defaults: string[];
  units: string[];
  dtypes: string[];
}

export const GRANULARITY_ORDER = ['hourly', 'daily', 'monthly', 'annual', 'normals'];

export const capitalize = (s: string) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);

/** Group parameters by id + name, preserving first-occurrence order */
export function parameterRows(raw: RawParameter[]): ParameterRow[] {
  const rows = new Map<string, ParameterRow>();
  for (const p of raw) {
    const key = `${p.id}::${p.name}`;
    let row = rows.get(key);
    if (!row) {
      row = { id: p.id, name: p.name || '—', granularities: [], defaults: [], units: [], dtypes: [] };
      rows.set(key, row);
    }
    if (!row.granularities.includes(p.granularity)) row.granularities.push(p.granularity);
    if (p.default && !row.defaults.includes(p.granularity)) row.defaults.push(p.granularity);
    const unit = p.unit ?? '—';
    if (!row.units.includes(unit)) row.units.push(unit);
    if (p.dtype && !row.dtypes.includes(p.dtype)) row.dtypes.push(p.dtype);
  }
  return [...rows.values()];
}

export function granularities(raw: { granularity: string }[]): string[] {
  const set = new Set(raw.map((r) => r.granularity));
  return [...GRANULARITY_ORDER.filter((g) => set.has(g)), ...[...set].filter((g) => !GRANULARITY_ORDER.includes(g))];
}

export function parameterNames(raw: RawParameter[]): Map<string, string> {
  const map = new Map<string, string>();
  for (const p of raw) if (!map.has(p.id)) map.set(p.id, p.name);
  return map;
}
