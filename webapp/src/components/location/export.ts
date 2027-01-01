/** Files with the data of the history or climate normals (framework-free) */
import type { License, Parameter, Row } from '~/utils/meteostat';
import type { Resolution } from './history';

/** Normals have months (1–12) as time */
export type ExportResolution = Resolution | 'normals';

export interface ExportInfo {
  name: string;
  /** Null: interpolated data for the coordinates */
  station: string | null;
  latitude: number;
  longitude: number;
  resolution: ExportResolution;
  /** Of the normals */
  period?: { start: number; end: number };
  /** Of the hours */
  timezone: string | null;
  units: Record<string, string>;
  attribution: string[];
  licenses: License[];
}

/** Parts of a file name, in any script */
export const slug = (...parts: Array<string | number | null | undefined>): string =>
  parts
    .filter(Boolean)
    .join('-')
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, '-')
    .replace(/^-|-$/g, '');

/** E.g. frankfurt-airport-10637-daily-2026-01-01-2026-12-31 */
export function fileName({ name, station, resolution, period }: ExportInfo, rows: Row[]): string {
  const [first, last] = period
    ? [period.start, period.end]
    : [rows[0], rows.at(-1)].map((row) => row?.time.slice(0, 10));
  return slug(name, station, resolution, first, last === first ? null : last);
}

/** The parameter codes as header, as in the API and the Python library */
export function toCsv(rows: Row[], parameters: Parameter[]): string {
  const lines = rows.map((row) => [row.time, ...parameters.map((key) => row[key] ?? '')].join(','));
  return [['time', ...parameters].join(','), ...lines].join('\n') + '\n';
}

export function toJson(rows: Row[], parameters: Parameter[], info: ExportInfo): string {
  const { units, ...meta } = info;
  return JSON.stringify(
    {
      meta: {
        ...meta,
        units: Object.fromEntries(parameters.filter((key) => units[key]).map((key) => [key, units[key]]))
      },
      data: rows.map((row) => ({
        time: row.time,
        ...Object.fromEntries(parameters.map((key) => [key, row[key] ?? null]))
      }))
    },
    null,
    2
  );
}

const DATE_FORMATS = { hourly: 'yyyy-mm-dd hh:mm', daily: 'yyyy-mm-dd', monthly: 'yyyy-mm' };

/** Date for spreadsheets, which don't know time zones; years are plain numbers, months of normals names */
function timeCell(time: string, resolution: ExportResolution, months: string[], asText: boolean) {
  if (resolution === 'normals') return { value: months[Number(time) - 1], align: 'left' as const };
  if (resolution === 'annual') return { value: Number(time), format: '0', align: 'left' as const };
  if (asText) return { value: time.replace('T', ' '), align: 'left' as const };
  const value = new Date(
    `${`${time}-01`.slice(0, time.length === 7 ? 10 : time.length)}${time.length > 10 ? 'Z' : ''}`
  );
  return { value, format: DATE_FORMATS[resolution], align: 'left' as const };
}

export interface ExcelLabels {
  time: string;
  data: string;
  info: string;
  /** Column names */
  parameter: (key: Parameter) => string;
  condition: (code: number) => string | null;
  /** Names of the months */
  months: string[];
  /** Rows of the second sheet */
  details: Array<[string, string]>;
}

/** Sheets for write-excel-file: the data with names and units, and where they come from */
export function toSheets(rows: Row[], parameters: Parameter[], info: ExportInfo, labels: ExcelLabels) {
  const header = [
    labels.time,
    ...parameters.map((key) => labels.parameter(key) + (info.units[key] ? ` (${info.units[key]})` : ''))
  ];
  // Spreadsheets have no dates before 1900
  const asText = rows.length > 0 && String(rows[0].time) < '1900';
  return [
    {
      sheet: labels.data,
      stickyRowsCount: 1,
      stickyColumnsCount: 1,
      columns: header.map((text, i) => ({ width: i ? Math.max(10, text.length + 2) : 18 })),
      data: [
        header.map((value, i) => ({
          value,
          fontWeight: 'bold' as const,
          align: i && parameters[i - 1] !== 'coco' ? ('right' as const) : ('left' as const)
        })),
        ...rows.map((row) => [
          timeCell(row.time, info.resolution, labels.months, asText),
          ...parameters.map((key) => {
            const value = row[key] ?? null;
            return key === 'coco' && value !== null ? labels.condition(value) : value;
          })
        ])
      ]
    },
    {
      sheet: labels.info,
      columns: [{ width: 22 }, { width: 80 }],
      data: labels.details.map(([label, value]) => [{ value: label, fontWeight: 'bold' as const }, value])
    }
  ];
}
