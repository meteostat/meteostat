import { describe, expect, it } from 'vitest';
import { fileName, toCsv, toJson, toSheets, type ExportInfo } from './export';

const info: ExportInfo = {
  name: 'Frankfurt Airport',
  station: '10637',
  latitude: 50.05,
  longitude: 8.6,
  resolution: 'hourly',
  timezone: 'Europe/Berlin',
  units: { temp: '°C', prcp: 'mm', wspd: 'km/h' },
  attribution: ['Meteostat'],
  licenses: [{ name: 'CC BY 4.0', url: null }]
};
const rows = [
  { time: '2026-12-24T00:00', temp: 7.7, prcp: 0, coco: 3 },
  { time: '2026-12-24T01:00', temp: null, prcp: 0.2, coco: null }
];
const labels = {
  time: 'Time',
  data: 'Data',
  info: 'Info',
  parameter: (key: string) => key.toUpperCase(),
  condition: (code: number) => `#${code}`,
  months: ['January', 'February'],
  details: [['Station', 'Frankfurt Airport']] as Array<[string, string]>
};

describe('fileName', () => {
  it('names location, resolution and period', () => {
    expect(fileName(info, rows)).toBe('frankfurt-airport-10637-hourly-2026-12-24');
    expect(fileName({ ...info, resolution: 'annual' }, [{ time: '1996' }, { time: '2025' }])).toBe(
      'frankfurt-airport-10637-annual-1996-2025'
    );
    expect(fileName({ ...info, name: 'Chicago O’Hare / «Москва»', station: null }, [{ time: '2026-01' }])).toBe(
      'chicago-o-hare-москва-hourly-2026-01'
    );
  });
});

describe('normals', () => {
  const normals = { ...info, resolution: 'normals' as const, period: { start: 1991, end: 2020 } };
  // The API gives months as numbers
  const months = [
    { time: 1, temp: 2.3 },
    { time: 2, temp: 3.1 }
  ] as any[];
  it('has the period in the file name and the names of the months', () => {
    expect(fileName(normals, months)).toBe('frankfurt-airport-10637-normals-1991-2020');
    expect(toCsv(months, ['temp'])).toBe('time,temp\n1,2.3\n2,3.1\n');
    expect(toSheets(months, ['temp'], normals, labels)[0].data.map((row: any) => row[0].value)).toEqual([
      'Time',
      'January',
      'February'
    ]);
    expect(JSON.parse(toJson(months, ['temp'], normals)).meta.period).toEqual({ start: 1991, end: 2020 });
  });
});

describe('dates before 1900', () => {
  it('are text in spreadsheets', () => {
    const times = (rows: any[]) =>
      toSheets(rows, ['temp'], { ...info, resolution: 'monthly' }, labels)[0].data.map((row: any) => row[0].value);
    expect(times([{ time: '1880-07' }, { time: '1901-01' }])).toEqual(['Time', '1880-07', '1901-01']);
    expect(times([{ time: '1901-01' }])[1]).toBeInstanceOf(Date);
  });
});

describe('toCsv', () => {
  it('leaves missing values empty and keeps zeros', () => {
    expect(toCsv(rows, ['temp', 'prcp'])).toBe('time,temp,prcp\n2026-12-24T00:00,7.7,0\n2026-12-24T01:00,,0.2\n');
  });
});

describe('toJson', () => {
  it('describes the data', () => {
    const { meta, data } = JSON.parse(toJson(rows, ['temp', 'coco'], info));
    expect(meta).toMatchObject({ station: '10637', units: { temp: '°C' }, attribution: ['Meteostat'] });
    expect(meta.units).toEqual({ temp: '°C' });
    expect(data[1]).toEqual({ time: '2026-12-24T01:00', temp: null, coco: null });
  });
});

describe('toSheets', () => {
  it('has names with units, dates and the names of conditions', () => {
    const [{ data }] = toSheets(rows, ['temp', 'coco'], info, labels);
    expect(data[0].map((cell: any) => cell.value)).toEqual(['Time', 'TEMP (°C)', 'COCO']);
    expect((data[1][0] as any).value.toISOString()).toBe('2026-12-24T00:00:00.000Z');
    expect(data[1].slice(1)).toEqual([7.7, '#3']);
    expect(data[2].slice(1)).toEqual([null, null]);
  });
  it('has dates for months and numbers for years', () => {
    const time = (time: string, resolution: any) =>
      (toSheets([{ time }], [], { ...info, resolution }, labels)[0].data[1][0] as any).value;
    expect(time('2026-02', 'monthly').toISOString()).toBe('2026-02-01T00:00:00.000Z');
    expect(time('2026-02-03', 'daily').toISOString()).toBe('2026-02-03T00:00:00.000Z');
    expect(time('2025', 'annual')).toBe(2025);
  });
});
