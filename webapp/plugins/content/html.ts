/**
 * Static HTML for build-time directives (doc cards, changelogs)
 * and fallbacks for interactive widgets (pre-render, feeds).
 */
import fs from 'node:fs';
import path from 'node:path';
import type { DocsCollection } from './collections/docs.ts';
import type { SidebarItem, WidgetName } from './types.ts';
import { parameterRows, capitalize, type RawParameter, type RawProvider } from './data.ts';
import { tableRows } from './chart.ts';

export interface ChangelogEntry {
  anchor: string;
  title: string;
  date: string;
  html: string;
}

const ESCAPES: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
export const esc = (value: unknown): string => String(value ?? '').replace(/[&<>"']/g, (c) => ESCAPES[c]);

const dateFormat = new Intl.DateTimeFormat('en-US', {
  year: 'numeric',
  month: 'short',
  day: 'numeric',
  timeZone: 'UTC'
});
const longDate = new Intl.DateTimeFormat('en-US', { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC' });
export const formatDate = (iso: string, long = false) => (long ? longDate : dateFormat).format(new Date(iso));

/** First prose paragraph of a Markdown body as plain text */
export function excerptOf(body: string, max = 180): string {
  const blocks = body
    .replace(/^(```|~~~)[\s\S]*?^\1/gm, '')
    .split(/\n\s*\n/)
    .map((b) => b.trim())
    .filter((b) => b && !/^(#|:::|::|<|\||!\[|-\s|\*\s|\d+\.\s|>|import\s)/.test(b));
  const text = (blocks[0] ?? '')
    .replace(/!\[[^\]]*\]\([^)]*\)/g, '')
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/[*_`]+/g, '')
    .replace(/\s+/g, ' ')
    .trim();
  return text.length > max ? text.slice(0, max).replace(/\s+\S*$/, '') + '…' : text;
}

/* -------------------------------------------------------------------------- */
/* Icons (inline SVG, 16px grid)                                              */
/* -------------------------------------------------------------------------- */

const svg = (d: string, cls = '') =>
  `<svg class="${cls}" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;

export const ICONS = {
  doc: svg(
    '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/><path d="M9 13h6M9 17h4"/>'
  ),
  folder: svg('<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>'),
  link: svg(
    '<path d="M14 4h6v6"/><path d="M20 4l-9 9"/><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>'
  ),
  arrow: svg('<path d="M5 12h14M13 6l6 6-6 6"/>', 'card-arrow'),
  rss: svg('<path d="M5 11a8 8 0 0 1 8 8M5 5a14 14 0 0 1 14 14"/><circle cx="6" cy="18" r="1.5" fill="currentColor"/>')
};

/* -------------------------------------------------------------------------- */
/* ::interface-cards                                                          */
/* -------------------------------------------------------------------------- */

/** The ways to access Meteostat data, for the docs landing page */
const INTERFACES = [
  {
    title: 'JSON API',
    text: 'Request station and point data over HTTP.',
    route: '/docs/api',
    tint: '#c2410c',
    icon: '<path d="m8 8-4 4 4 4M16 8l4 4-4 4M14 4l-4 16"/>'
  },
  {
    title: 'MCP Server',
    text: 'Ask Claude, ChatGPT, Copilot and other AI agents about the weather.',
    route: '/docs/mcp',
    tint: '#b4337f',
    icon: '<path d="M4 5h16v11H10l-4 4v-4H4z"/><path d="M8 9h8M8 12h5"/>'
  },
  {
    title: 'Python Library',
    text: 'Fetch, interpolate and analyse time series with Pandas.',
    route: '/docs/python',
    tint: '#0678be',
    icon: '<path d="M12 3c-3 0-4 1.3-4 3v2h4M12 21c3 0 4-1.3 4-3v-2h-4"/><path d="M8 8H6c-1.7 0-3 1-3 4s1.3 4 3 4h2v-2.5C8 12 9 11 10.5 11h3c1.5 0 2.5-1 2.5-2.5V6"/><path d="M16 16h2c1.7 0 3-1 3-4s-1.3-4-3-4h-2"/>'
  },
  {
    title: 'Command Line',
    text: 'Query stations and time series straight from your terminal.',
    route: '/docs/cli',
    tint: '#0f8a5f',
    icon: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="m7 9 3 3-3 3M13 15h4"/>'
  },
  {
    title: 'Datasets',
    text: 'Download complete hourly, daily and monthly data dumps.',
    route: '/docs/data',
    tint: '#7c4dcc',
    icon: '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v6c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 11v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>'
  }
];

export function interfaceCardsHtml(): string {
  const cards = INTERFACES.map(
    (c) =>
      `<a class="doc-card" href="${esc(c.route)}"><span class="doc-card-icon" style="--tint: ${c.tint}">${svg(c.icon)}</span><span class="doc-card-body"><span class="doc-card-title">${esc(c.title)}</span><span class="doc-card-text">${esc(c.text)}</span></span>${ICONS.arrow}</a>`
  );
  return `<div class="doc-cards">${cards.join('')}</div>`;
}

/* -------------------------------------------------------------------------- */
/* ::doc-cards                                                                */
/* -------------------------------------------------------------------------- */

const countDocs = (items: SidebarItem[]): number =>
  items.reduce(
    (n, i) => n + (i.type === 'doc' ? 1 : i.type === 'category' ? (i.route ? 1 : 0) + countDocs(i.items) : 0),
    0
  );

export function docCardsHtml(
  docs: DocsCollection,
  excerpts: Map<string, string>,
  file: string,
  skipCurrent: boolean
): string {
  const doc = docs.byFile.get(file);
  if (!doc) return '';
  void skipCurrent; // the current page is always skipped: linking to itself is never useful
  const items = (docs.cardItems.get(doc.route) ?? []).filter(
    (i) => !(i.type !== 'link' && 'route' in i && i.route === doc.route)
  );
  const cards = items
    .map((item) => {
      if (item.type === 'link') {
        return `<a class="doc-card" href="${esc(item.href)}" target="_blank" rel="noopener noreferrer"><span class="doc-card-icon">${ICONS.link}</span><span class="doc-card-body"><span class="doc-card-title">${esc(item.label)}</span><span class="doc-card-text">${esc(new URL(item.href).hostname)}</span></span>${ICONS.arrow}</a>`;
      }
      const route = item.route;
      if (!route) return '';
      const isCategory = item.type === 'category';
      const text = isCategory ? `${countDocs(item.items)} pages` : (excerpts.get(route) ?? '');
      return `<a class="doc-card" href="${esc(route)}"><span class="doc-card-icon">${isCategory ? ICONS.folder : ICONS.doc}</span><span class="doc-card-body"><span class="doc-card-title">${esc(item.label)}</span>${text ? `<span class="doc-card-text">${esc(text)}</span>` : ''}</span>${ICONS.arrow}</a>`;
    })
    .filter(Boolean);
  return cards.length ? `<div class="doc-cards">${cards.join('')}</div>` : '';
}

/* -------------------------------------------------------------------------- */
/* ::changelog                                                                */
/* -------------------------------------------------------------------------- */

export const changelogFeeds = (id: string) => ({
  rss: `/docs/changelog/${id}/rss.xml`,
  atom: `/docs/changelog/${id}/atom.xml`
});

export function changelogHtml(id: string, entries: ChangelogEntry[]): string {
  const feeds = changelogFeeds(id);
  const subscribe = `<p class="changelog-subscribe">${ICONS.rss}<span>Subscribe to changes via <a href="${feeds.rss}">RSS</a> or <a href="${feeds.atom}">Atom</a>.</span></p>`;
  if (!entries.length)
    return `<div class="changelog">${subscribe}<p class="changelog-empty">No changes have been made to this dataset so far.</p></div>`;
  const items = entries
    .map(
      (e, i) =>
        `<article class="changelog-entry" id="${esc(e.anchor)}"><div class="changelog-marker" aria-hidden="true"></div><header class="changelog-header"><a class="changelog-title" href="#${esc(e.anchor)}">${esc(e.title)}</a>${i === 0 ? '<span class="changelog-badge">Latest</span>' : ''}<time datetime="${esc(e.date)}">${formatDate(e.date, true)}</time></header><div class="changelog-body">${e.html}</div></article>`
    )
    .join('');
  return `<div class="changelog">${subscribe}<div class="changelog-entries">${items}</div></div>`;
}

/* -------------------------------------------------------------------------- */
/* Widget fallbacks                                                           */
/* -------------------------------------------------------------------------- */

export function fallbackRenderer(projectRoot: string) {
  const read = <T>(name: string): T => JSON.parse(fs.readFileSync(path.join(projectRoot, 'src/data', name), 'utf8'));
  return (widget: WidgetName, props: Record<string, any>): string => {
    if (widget === 'mermaid') return `<pre class="mermaid-source">${esc(props.code)}</pre>`;
    if (widget === 'chart') {
      const { header, rows } = tableRows(props.spec);
      const cell = (text: string) => esc(text).replace(/`([^`]+)`/g, '<code>$1</code>');
      const head = header.map((h) => `<th>${cell(h)}</th>`).join('');
      const body = rows
        .map((r) => `<tr>${r.map((c, i) => (i ? `<td>${cell(c)}</td>` : `<th>${cell(c)}</th>`)).join('')}</tr>`)
        .join('');
      const caption = props.spec.caption ? `<p>${cell(props.spec.caption)}</p>` : '';
      return `<figure class="chart-fallback"><div class="table-wrapper"><table class="table"><caption>${cell(props.spec.title)}</caption><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>${caption}</figure>`;
    }
    if (widget === 'parameters-table') {
      const rows = parameterRows(read<RawParameter[]>('parameters.json'))
        .map(
          (r) =>
            `<tr><td><code>${esc(r.id)}</code></td><td><code>Parameter.${esc(r.id.toUpperCase())}</code></td><td>${esc(r.name)}</td><td>${r.granularities
              .map((g) => (r.defaults.includes(g) ? `<strong>${capitalize(g)}</strong>` : capitalize(g)))
              .join(', ')}</td><td>${esc(r.units.join(', '))}</td><td>${esc(r.dtypes.join(', '))}</td></tr>`
        )
        .join('');
      return `<div class="table-wrapper"><table class="table"><caption>Available meteorological parameters</caption><thead><tr><th>ID</th><th>Enumeration</th><th>Name</th><th>Granularity</th><th>Unit(s)</th><th>Type(s)</th></tr></thead><tbody>${rows}</tbody></table></div>`;
    }
    if (widget === 'providers-table') {
      const rows = read<RawProvider[]>('providers.json')
        .map(
          (p) =>
            `<tr><td><code>${esc(p.id)}</code></td><td>${p.enumeration === null ? '—' : `<code>Provider.${esc(p.id.toUpperCase())}</code>`}</td><td>${esc(p.name)}</td><td>${capitalize(p.granularity)}</td><td>${p.parameters.map((x) => `<code>${esc(x)}</code>`).join(' ')}</td></tr>`
        )
        .join('');
      return `<div class="table-wrapper"><table class="table"><caption>Available data providers</caption><thead><tr><th>ID</th><th>Enumeration</th><th>Name</th><th>Granularity</th><th>Parameters</th></tr></thead><tbody>${rows}</tbody></table></div>`;
    }
    return '';
  };
}
