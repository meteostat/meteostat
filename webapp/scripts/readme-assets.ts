/**
 * Generates the images of the repository README in .github/assets:
 *  - banner.svg: logo, name and tagline over warming stripes (Berlin, src/data/stripes.json)
 *  - reach.svg: the reach numbers (REACH in src/sponsors/index.ts)
 * Both adapt to GitHub's light and dark themes. Run by the Webapp Sync Sponsors workflow, or by hand:
 *
 *   npx tsx scripts/readme-assets.ts
 */
import fs from 'node:fs';
import stripes from '../src/data/stripes.json' with { type: 'json' };
import { REACH } from '../src/sponsors/index.ts';

const OUT = new URL('../../.github/assets/', import.meta.url);
const FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif";

// Same palette and scale as the home page (src/components/home/HeroStripes.vue)
const PALETTE = [
  '#08306b',
  '#08519c',
  '#2171b5',
  '#4292c6',
  '#6baed6',
  '#9ecae1',
  '#c6dbef',
  '#deebf7',
  '#fee0d2',
  '#fcbba1',
  '#fc9272',
  '#fb6a4a',
  '#ef3b2c',
  '#cb181d',
  '#a50f15',
  '#67000d'
];
const BASELINE = [1961, 1990];

const mean = (values: number[]) => values.reduce((sum, v) => sum + v, 0) / values.length;

/** Colours of one station's stripes, oldest first */
function stripeColors(tavg: Record<string, number | null>): { year: number; color: string }[] {
  const values = Object.entries(tavg).map(([year, value]) => ({ year: Number(year), value }));
  const baseline = values
    .filter((v) => v.year >= BASELINE[0] && v.year <= BASELINE[1] && v.value !== null)
    .map((v) => v.value as number);
  const baselineMean = mean(baseline);
  const range = 2.6 * Math.sqrt(mean(baseline.map((v) => (v - baselineMean) ** 2)));
  return values.map(({ year, value }) => {
    if (value === null) return { year, color: '#e4e8ee' };
    const position = ((value - baselineMean) / range + 1) / 2;
    const step = Math.min(PALETTE.length - 1, Math.max(0, Math.floor(position * PALETTE.length)));
    return { year, color: PALETTE[step] };
  });
}

function banner(): string {
  const W = 1280;
  const H = 400;
  const berlin = stripes.find((s) => s.key === 'berlin') ?? stripes[0];
  const bars = stripeColors(berlin.tavg as Record<string, number | null>);
  const bar = W / bars.length;
  const rects = bars
    .map(
      ({ color }, i) =>
        `<rect x="${(i * bar).toFixed(2)}" y="0" width="${(bar + 0.6).toFixed(2)}" height="${H}" fill="${color}"/>`
    )
    .join('');
  const first = bars[0].year;
  const last = bars[bars.length - 1].year;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="Meteostat: the weather's record keeper">
  <style>
    .fade-0 { stop-color: #ffffff; stop-opacity: 0.97; }
    .fade-1 { stop-color: #ffffff; stop-opacity: 0.9; }
    .fade-2 { stop-color: #ffffff; stop-opacity: 0; }
    .title { fill: #0f172a; }
    .tagline { fill: #0678be; }
    .text { fill: #475569; }
    @media (prefers-color-scheme: dark) {
      .fade-0 { stop-color: #0d1117; stop-opacity: 0.97; }
      .fade-1 { stop-color: #0d1117; stop-opacity: 0.9; }
      .fade-2 { stop-color: #0d1117; stop-opacity: 0; }
      .title { fill: #f0f6fc; }
      .tagline { fill: #4aa3df; }
      .text { fill: #9198a1; }
    }
  </style>
  <defs>
    <clipPath id="card"><rect width="${W}" height="${H}" rx="24"/></clipPath>
    <linearGradient id="fade" x1="0" x2="1" y1="0" y2="0">
      <stop offset="0" class="fade-0"/>
      <stop offset="0.5" class="fade-1"/>
      <stop offset="0.78" class="fade-2"/>
    </linearGradient>
  </defs>
  <g clip-path="url(#card)">
    ${rects}
    <rect width="${W}" height="${H}" fill="url(#fade)"/>
  </g>
  <g transform="translate(72 104) scale(0.2478)">
    <path fill="#0678be" d="M313.5,331.5h-288c-9.9,0-18-8.1-18-18v-288c0-9.9,8.1-18,18-18h288c9.9,0,18,8.1,18,18v288C331.5,323.4,323.4,331.5,313.5,331.5z"/>
    <circle fill="#fff" cx="66.5" cy="272" r="30"/>
    <path fill="#fff" d="M172,302h-20c-9.9,0-18-8.1-18-18V163.5c0-9.9,8.1-18,18-18h20c9.9,0,18,8.1,18,18V284C190,293.9,181.9,302,172,302z"/>
    <path fill="#fff" d="M274,302h-20c-9.9,0-18-8.1-18-18V77.5c0-9.9,8.1-18,18-18h20c9.9,0,18,8.1,18,18V284C292,293.9,283.9,302,274,302z"/>
  </g>
  <text class="title" x="176" y="174" font-family="${FONT}" font-size="76" font-weight="800" letter-spacing="-2">Meteostat</text>
  <text class="tagline" x="76" y="240" font-family="${FONT}" font-size="30" font-weight="650">The Weather's Record Keeper</text>
  <text class="text" x="76" y="282" font-family="${FONT}" font-size="21">Open weather and climate data for thousands of stations worldwide</text>
  <rect x="${W - 344}" y="${H - 54}" width="320" height="32" rx="16" fill="#000000" fill-opacity="0.35"/>
  <text x="${W - 184}" y="${H - 33}" text-anchor="middle" fill="#ffffff" font-family="${FONT}" font-size="14" font-weight="600">Berlin · annual mean temperature ${first}–${last}</text>
</svg>
`;
}

function reach(): string {
  const W = 1280;
  const H = 170;
  const compact = new Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 0 });
  const stats = [
    [REACH.downloads, 'Python downloads / month'],
    [REACH.visitors, 'website visitors / month'],
    [REACH.stars, 'stars on GitHub'],
    [REACH.apiUsers, 'API users'],
    [REACH.requests, 'API and data requests / month']
  ] as const;
  const col = (W - 4) / stats.length;
  const cells = stats
    .map(([value, label], i) => {
      const x = 2 + col * i + col / 2;
      const divider = i ? `<line class="line" x1="${2 + col * i}" x2="${2 + col * i}" y1="34" y2="${H - 34}"/>` : '';
      return `${divider}
  <text class="value" x="${x}" y="88" text-anchor="middle" font-family="${FONT}" font-size="46" font-weight="800" letter-spacing="-1">${compact.format(value)}+</text>
  <text class="label" x="${x}" y="122" text-anchor="middle" font-family="${FONT}" font-size="16">${label}</text>`;
    })
    .join('');
  const asOf = new Date(REACH.asOf).toLocaleDateString('en', { month: 'long', year: 'numeric', timeZone: 'UTC' });
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H + 30}" viewBox="0 0 ${W} ${H + 30}" role="img" aria-label="Meteostat by the numbers">
  <style>
    .card { fill: #f6f8fa; stroke: #d1d9e0; }
    .line { stroke: #d1d9e0; }
    .value { fill: #0678be; }
    .label { fill: #59636e; }
    @media (prefers-color-scheme: dark) {
      .card { fill: #151b23; stroke: #3d444d; }
      .line { stroke: #3d444d; }
      .value { fill: #4aa3df; }
      .label { fill: #9198a1; }
    }
  </style>
  <rect class="card" x="1" y="1" width="${W - 2}" height="${H - 2}" rx="20" stroke-width="2"/>${cells}
  <text class="label" x="${W - 8}" y="${H + 24}" text-anchor="end" font-family="${FONT}" font-size="14">As of ${asOf}</text>
</svg>
`;
}

fs.mkdirSync(OUT, { recursive: true });
fs.writeFileSync(new URL('banner.svg', OUT), banner());
fs.writeFileSync(new URL('reach.svg', OUT), reach());
console.log('README assets: banner.svg, reach.svg');
