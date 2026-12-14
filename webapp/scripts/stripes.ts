/**
 * Regenerates src/data/stripes.json, the annual mean temperatures behind the warming stripes
 * on the home page. Run once a year, after the previous year is complete:
 *
 *   npx tsx scripts/stripes.ts
 *
 * Annual means are only computed for years with data in all 12 months; other years are null
 * (shown as a grey stripe).
 */
import fs from 'node:fs';

const API = 'https://d.meteostat.net/app/proxy/stations/monthly';
const OUT = new URL('../src/data/stripes.json', import.meta.url);

/** Shared time axis for all stations */
const FIRST_YEAR = 1955;
const LAST_YEAR = new Date().getFullYear() - 1;

/** key: i18n key of the city name in HeroStripes.vue */
const STATIONS = [
  { key: 'berlin', id: '10384' },
  { key: 'newYork', id: '72503' },
  { key: 'tokyo', id: '47662' },
  { key: 'moscow', id: '27612' },
  { key: 'adelaide', id: '94672' }
];

const result = [];
for (const { key, id } of STATIONS) {
  const response = await fetch(`${API}?station=${id}&start=${FIRST_YEAR}-01-01&end=${LAST_YEAR}-12-31`);
  if (!response.ok) throw new Error(`${id}: HTTP ${response.status}`);
  const { data } = (await response.json()) as { data: { date: string; tavg: number | null }[] };

  const months = new Map<number, number[]>();
  for (const { date, tavg } of data) {
    if (tavg === null) continue;
    const year = Number(date.slice(0, 4));
    months.set(year, [...(months.get(year) ?? []), tavg]);
  }

  const tavg: Record<string, number | null> = {};
  for (let year = FIRST_YEAR; year <= LAST_YEAR; year++) {
    const values = months.get(year) ?? [];
    tavg[year] = values.length === 12 ? Math.round((values.reduce((a, b) => a + b, 0) / 12) * 100) / 100 : null;
  }
  const missing = Object.entries(tavg).filter(([, v]) => v === null);
  console.log(`${key} (${id}): ${missing.length ? `missing ${missing.map(([y]) => y).join(', ')}` : 'complete'}`);
  result.push({ key, station: id, tavg });
}

fs.writeFileSync(OUT, JSON.stringify(result, null, 2) + '\n');
console.log(`Wrote ${OUT.pathname}`);
