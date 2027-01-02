/**
 * Meteostat edge worker
 *
 * Serves the Vite SPA from Workers Static Assets and pre-renders what crawlers
 * that don't execute JavaScript need (search engines, link previews, AI crawlers).
 * Files and page views in browsers bypass it (see wrangler.jsonc), so the SPA has to work
 * without it:
 *
 *  - <title>, description, canonical, hreflang, Open Graph and <html lang>
 *  - a plain-text summary inside #app (replaced by Vue on mount)
 *  - real HTTP status codes: 404 for unknown pages, 301 for legacy URLs
 *  - /docs (English-only): static pages generated at build time
 *    (SSG, scripts/ssg.ts) with real 404s
 *  - dev.meteostat.net: 301 to /docs (former Docusaurus site)
 *
 * Everything the worker injects into <head> is marked with data-edge; the SPA
 * removes those tags on startup and manages <head> itself (src/main.ts).
 *
 * Routes mirror src/router/index.ts — keep both in sync.
 */
import { SUPPORTED_LOCALES, DEFAULT_LOCALE } from '../src/i18n/locales';
import {
  appTitle,
  appDescription,
  locationTitle,
  locationDescription,
  stationsTitle,
  stationsDescription,
  mapsTitle,
  mapsDescription,
  localizedUrl,
  alternateLinks,
  SITE_URL
} from '../src/seo/meta';
import { LOCATION_TABS, isHistoryQuery, tabPath, type LocationTab } from '../src/seo/tabs';
import { inventoryRange, type Granularity, type InventoryRow } from '../src/utils/inventory';
import metaLabels from '../src/components/panels/Meta.i18n.json';
import { devSiteRedirect, blogRedirect, docsRedirect } from '../src/seo/redirects';

interface Env {
  ASSETS: Fetcher;
  /** Meteostat API base URL (wrangler.jsonc vars; overridable for testing) */
  API_BASE?: string;
  /** Identifies the worker to the API, which then doesn't limit it like a single visitor (secret) */
  API_SECRET?: string;
}

const DEFAULT_API = 'https://api.meteostat.net';
let API = DEFAULT_API;
let API_SECRET: string | undefined;
const API_TIMEOUT_MS = 4000;
/**
 * Seconds at the edge by status. Other responses (rate limit, outages) are never cached: with a
 * plain cacheTtl, a single error would stay on the page for the whole time.
 */
const API_CACHE_TTL = { '200-299': 60 * 60 * 24, '300-403': -1, '404': 60 * 60, '405-599': -1 };

/** Pages that exist in every language (mirrors translateableRoutes in Footer.vue) */
const TRANSLATED_STATIC_PAGES = new Set(['/sponsor', '/about', '/support']);
/** Former pages merged into /sponsor (old path → new path, both without locale) */
const MOVED_PAGES: Record<string, string> = { '/donate': '/sponsor', '/patrons': '/sponsor' };
/** Imprint and privacy policy, now docs pages (old app path → docs path) */
const LEGAL_PAGES: Record<string, string> = { '/legal': '/docs/imprint', '/privacy': '/docs/privacy' };

interface PageMeta {
  status: number;
  locale: string;
  title: string;
  description: string;
  /** Path without locale prefix for canonical + og:url; omitted for 404s */
  canonicalPath?: string;
  /** Emit hreflang alternates for canonicalPath */
  translated?: boolean;
  noindex?: boolean;
  og?: { type?: string; image?: string; publishedTime?: string };
  /** Trusted HTML placed inside #app for non-JS crawlers */
  body?: string;
}

/* -------------------------------------------------------------------------- */
/* Helpers                                                                    */
/* -------------------------------------------------------------------------- */

const ESCAPES: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
const esc = (value: unknown): string => String(value ?? '').replace(/[&<>"']/g, (c) => ESCAPES[c]);

function redirect(location: URL | string, status: 301 | 302, extraHeaders: Record<string, string> = {}): Response {
  return new Response(null, { status, headers: { location: String(location), ...extraHeaders } });
}

function negotiateLocale(request: Request): string {
  const header = request.headers.get('accept-language') ?? '';
  const preferred = header
    .split(',')
    .map((part) => {
      const [tag, q] = part.trim().split(';q=');
      return { lang: tag.slice(0, 2).toLowerCase(), q: q ? Number(q) : 1 };
    })
    .sort((a, b) => b.q - a.q);
  return preferred.find((p) => SUPPORTED_LOCALES.includes(p.lang))?.lang ?? DEFAULT_LOCALE;
}

type ApiResult<T> = { ok: true; data: T | null } | { ok: false };

/**
 * Fetch from the Meteostat API. Distinguishes "does not exist" (ok + null) from
 * "API unavailable" (not ok) so an API outage never turns pages into 404s.
 */
async function api<T>(path: string): Promise<ApiResult<T>> {
  try {
    const response = await fetch(`${API}${path}`, {
      headers: { origin: SITE_URL, ...(API_SECRET && { 'x-webapp-secret': API_SECRET }) },
      cf: { cacheTtlByStatus: API_CACHE_TTL, cacheEverything: true },
      // Don't pass the secret on to another host
      redirect: 'manual',
      signal: AbortSignal.timeout(API_TIMEOUT_MS)
    });
    if (response.status === 404) return { ok: true, data: null };
    if (!response.ok) return { ok: false };
    const json = (await response.json()) as { data?: unknown };
    return { ok: true, data: (json?.data as T | undefined) ?? null };
  } catch {
    return { ok: false };
  }
}

function labels(locale: string): Record<string, string> {
  const all = metaLabels as Record<string, Record<string, string>>;
  return all[locale] ?? all[DEFAULT_LOCALE];
}

function factList(rows: Array<[string, unknown]>): string {
  const items = rows
    .filter(([, value]) => value !== null && value !== undefined && value !== '')
    .map(([label, value]) => `<dt>${esc(label)}</dt><dd>${esc(value)}</dd>`)
    .join('');
  return `<dl>${items}</dl>`;
}

/* -------------------------------------------------------------------------- */
/* Page resolvers                                                             */
/* -------------------------------------------------------------------------- */

function defaultPage(locale: string, path: string, translated: boolean): PageMeta {
  return {
    status: 200,
    locale,
    title: appTitle(locale),
    description: appDescription(locale),
    canonicalPath: path,
    translated
  };
}

function notFound(locale: string): PageMeta {
  return { status: 404, locale, title: appTitle(locale), description: appDescription(locale), noindex: true };
}

interface Station {
  id: string;
  name: string;
  names?: Record<string, string>;
  country: string;
  region: string | null;
  latitude: number;
  longitude: number;
  elevation: number | null;
  timezone: string | null;
  identifiers?: Record<string, string>;
}

async function stationPage(locale: string, id: string, tab: LocationTab): Promise<PageMeta> {
  const path = `/station/${id}${tabPath(tab)}`;
  const endpoint = `/stations/${encodeURIComponent(id)}`;
  const [result, inventory] = await Promise.all([api<Station>(endpoint), api<InventoryRow[]>(`${endpoint}/inventory`)]);
  if (!result.ok) return defaultPage(locale, path, true);
  const station = result.data;
  if (!station?.id) return notFound(locale);

  const name = station.names?.[locale] || station.name;
  const description = locationDescription(tab, 'station', name, station.country, locale);
  const l = labels(locale);
  const range = (granularity: Granularity) => {
    const period = inventory.ok && inventory.data ? inventoryRange(inventory.data, granularity) : null;
    return period ? `${period.start} – ${period.end}` : null;
  };

  return {
    status: 200,
    locale,
    title: locationTitle(tab, 'station', name, locale),
    description,
    canonicalPath: path,
    translated: true,
    body:
      `<h1>${esc(name)}</h1><p>${esc(description)}</p>` +
      factList([
        [l.country, station.country],
        [l.region, station.region],
        [l.elevation, station.elevation != null ? `${station.elevation} m` : null],
        [l.timezone, station.timezone],
        [l.coordinates, `${station.latitude}, ${station.longitude}`]
      ]) +
      `<h2>${esc(l.stationIdentifiers)}</h2>` +
      factList([
        ['Meteostat', station.id],
        [l.national, station.identifiers?.national],
        ['WMO', station.identifiers?.wmo],
        ['ICAO', station.identifiers?.icao],
        ['IATA', station.identifiers?.iata]
      ]) +
      `<h2>${esc(l.inventory)}</h2>` +
      factList([
        [l.hourly, range('hourly')],
        [l.daily, range('daily')],
        [l.monthly, range('monthly')]
      ])
  };
}

interface Place {
  id: string;
  name: string;
  country: string;
  region: string | null;
  location: { latitude: number; longitude: number; elevation: number | null };
  timezone: string;
}

async function placePage(locale: string, id: string, tab: LocationTab): Promise<PageMeta> {
  const path = `/place/${id}${tabPath(tab)}`;
  const result = await api<Place>(`/app/places/${encodeURIComponent(id)}?lang=${locale}`);
  if (!result.ok) return defaultPage(locale, path, true);
  const place = result.data;
  if (!place?.id) return notFound(locale);

  const description = locationDescription(tab, 'place', place.name, place.country, locale);
  const l = labels(locale);

  return {
    status: 200,
    locale,
    title: locationTitle(tab, 'place', place.name, locale),
    description,
    canonicalPath: `/place/${place.id}${tabPath(tab)}`,
    translated: true,
    body:
      `<h1>${esc(place.name)}</h1><p>${esc(description)}</p>` +
      factList([
        [l.country, place.country],
        [l.region, place.region],
        [l.elevation, place.location?.elevation != null ? `${place.location.elevation} m` : null],
        [l.timezone, place.timezone],
        [l.coordinates, place.location ? `${place.location.latitude}, ${place.location.longitude}` : null]
      ])
  };
}

/** Links from before there were tabs: the date range and the table view belong to the history */
const historyPath = (url: URL): string =>
  isHistoryQuery(Object.fromEntries(url.searchParams)) ? tabPath('history') : '';

/** Old place URLs (/place/:country/:slug) → 301 to /place/:geonameid */
async function legacyPlaceRedirect(
  locale: string,
  url: URL,
  country: string,
  id: string
): Promise<Response | PageMeta> {
  const path = `/app/places/legacy?country=${encodeURIComponent(country)}&id=${encodeURIComponent(id)}`;
  const result = await api<{ id: string }>(path);
  // API unavailable: serve the shell (the SPA router resolves it), but never declare the legacy URL canonical
  if (!result.ok) return { ...defaultPage(locale, '', false), canonicalPath: undefined };
  if (!result.data?.id) return notFound(locale);
  return redirect(new URL(`/${locale}/place/${result.data.id}${historyPath(url)}${url.search}`, url), 301);
}

async function resolvePage(locale: string, path: string, url: URL): Promise<Response | PageMeta> {
  if (path === '/') return defaultPage(locale, '', true);
  if (TRANSLATED_STATIC_PAGES.has(path)) return defaultPage(locale, path, true);
  if (path === '/maps') {
    return { ...defaultPage(locale, path, true), title: mapsTitle(locale), description: mapsDescription(locale) };
  }
  if (path === '/stations') {
    return {
      ...defaultPage(locale, path, true),
      title: stationsTitle(locale),
      description: stationsDescription(locale)
    };
  }
  if (LEGAL_PAGES[path]) return redirect(new URL(LEGAL_PAGES[path], url), 301);
  if (MOVED_PAGES[path]) return redirect(new URL(`/${locale}${MOVED_PAGES[path]}${url.search}`, url), 301);

  const segments = path.slice(1).split('/').map(decodeURIComponent);
  const [section, a, b] = segments;
  const n = segments.length;

  // Stations and places: the overview, or one of the other tabs
  const isLocation = section === 'station' || (section === 'place' && /^\d+$/.test(a ?? ''));
  const tab = n === 2 ? 'overview' : LOCATION_TABS.find((key) => key !== 'overview' && key === b);
  if (isLocation && a && tab && (n === 2 || n === 3)) {
    if (n === 2 && historyPath(url))
      return redirect(new URL(`/${locale}${path}${historyPath(url)}${url.search}`, url), 301);
    return section === 'station' ? stationPage(locale, a, tab) : placePage(locale, a, tab);
  }
  if (section === 'place' && n === 3 && /^[a-zA-Z]{2}$/.test(a)) return legacyPlaceRedirect(locale, url, a, b);

  return notFound(locale);
}

/* -------------------------------------------------------------------------- */
/* Docs (English-only, static pages generated at build time)                */
/* -------------------------------------------------------------------------- */

const DOCS_PATH = /^\/docs(\/|$)/;
/** Former blog, with or without locale prefix (/blog/…, /de/blog/…) */
const FORMER_BLOG = new RegExp(`^(?:/(${SUPPORTED_LOCALES.join('|')}))?/blog(/.*)?$`);

/**
 * Pre-rendered page (SSG, scripts/ssg.ts) for a docs path, or null.
 * The asset layer maps /docs/python to docs/python.html; unknown paths fall back to the SPA
 * shell (not_found_handling), which lacks the data-ssg marker.
 */
async function staticPage(env: Env, url: URL, path: string): Promise<string | null> {
  const response = await env.ASSETS.fetch(new Request(new URL(path, url)));
  if (!response.ok || !response.headers.get('content-type')?.includes('text/html')) return null;
  const html = await response.text();
  return html.includes('<div id="app" class="h-100" data-ssg>') ? html : null;
}

function htmlResponse(html: string, status: number, isHead: boolean): Response {
  return new Response(isHead ? null : html, {
    status,
    headers: {
      'content-type': 'text/html; charset=utf-8',
      'cache-control': 'public, max-age=0, must-revalidate'
    }
  });
}

async function handleContent(request: Request, env: Env, url: URL): Promise<Response> {
  // Trailing slashes are never canonical
  if (url.pathname.length > 1 && url.pathname.endsWith('/')) {
    url.pathname = url.pathname.replace(/\/+$/, '');
    return redirect(url, 301);
  }
  const isHead = request.method === 'HEAD';
  const path = decodeURIComponent(url.pathname);

  // Removed docs pages → their replacement
  const moved = docsRedirect(path);
  if (moved) return redirect(new URL(`${moved}${url.search}`, url), 301);

  // Underscore segments are internal (e.g. the pre-rendered 404 pages)
  if (!/\/_/.test(path)) {
    const page = await staticPage(env, url, path);
    if (page) return htmlResponse(page, 200, isHead);
    // Files under /docs (feeds, raw Markdown, JSON, llms.txt) are served as-is;
    // doc routes may contain dots too (/docs/python/api/meteostat.Point), hence the order
    if (/\.[a-z0-9]+$/i.test(url.pathname)) return env.ASSETS.fetch(request);
  }

  const notFoundHtml = await staticPage(env, url, '/docs/_404');
  if (notFoundHtml) return htmlResponse(notFoundHtml, 404, isHead);
  return renderShell(env, url, notFound('en'), isHead);
}

/* -------------------------------------------------------------------------- */
/* HTML rendering                                                             */
/* -------------------------------------------------------------------------- */

function headTags(meta: PageMeta): string {
  const tags: string[] = [];
  const add = (html: string) => tags.push(html.replace(/^<(\w+)/, '<$1 data-edge'));

  add(`<title>${esc(meta.title)}</title>`);
  add(`<meta name="description" content="${esc(meta.description)}">`);
  add(`<meta property="og:title" content="${esc(meta.title)}">`);
  add(`<meta property="og:description" content="${esc(meta.description)}">`);
  add(`<meta property="og:type" content="${esc(meta.og?.type ?? 'website')}">`);
  add(`<meta name="twitter:card" content="${meta.og?.image ? 'summary_large_image' : 'summary'}">`);
  if (meta.og?.image) add(`<meta property="og:image" content="${esc(meta.og.image)}">`);
  if (meta.og?.publishedTime) add(`<meta property="article:published_time" content="${esc(meta.og.publishedTime)}">`);

  if (meta.canonicalPath !== undefined) {
    const canonical = localizedUrl(meta.locale, meta.canonicalPath);
    add(`<link rel="canonical" href="${esc(canonical)}">`);
    add(`<meta property="og:url" content="${esc(canonical)}">`);
    if (meta.translated) {
      for (const link of alternateLinks(meta.canonicalPath)) {
        add(`<link rel="alternate" hreflang="${link.hreflang}" href="${esc(link.href)}">`);
      }
    }
  }
  return tags.join('');
}

async function renderShell(env: Env, url: URL, meta: PageMeta, isHead: boolean): Promise<Response> {
  // Fresh request without conditional headers, so the asset layer never answers 304
  const shell = await env.ASSETS.fetch(new Request(new URL('/', url)));

  const rewritten = new HTMLRewriter()
    // Defaults of index.html
    .on('head > [data-edge]', {
      element(el) {
        el.remove();
      }
    })
    .on('html', {
      element(el) {
        el.setAttribute('lang', meta.locale);
      }
    })
    .on('meta[name="robots"]', {
      element(el) {
        if (meta.noindex) {
          el.setAttribute('content', 'noindex');
          el.setAttribute('data-edge', '');
        }
      }
    })
    .on('head', {
      element(el) {
        el.append(headTags(meta), { html: true });
      }
    })
    .on('#app', {
      element(el) {
        if (meta.body) el.setInnerContent(`<main class="container py-4">${meta.body}</main>`, { html: true });
      }
    })
    .transform(shell);

  const headers = new Headers(rewritten.headers);
  headers.set('content-type', 'text/html; charset=utf-8');
  headers.set('cache-control', 'public, max-age=0, must-revalidate');
  headers.delete('etag'); // content now depends on the URL, not just index.html
  headers.delete('content-length');

  return new Response(isHead ? null : rewritten.body, { status: meta.status, headers });
}

/* -------------------------------------------------------------------------- */
/* Entry                                                                      */
/* -------------------------------------------------------------------------- */

export default {
  async fetch(request, env): Promise<Response> {
    API = env.API_BASE || DEFAULT_API;
    API_SECRET = env.API_SECRET;
    const url = new URL(request.url);

    if (request.method !== 'GET' && request.method !== 'HEAD') {
      return env.ASSETS.fetch(request);
    }

    // Malformed percent-encoding, which can't be decoded below
    try {
      decodeURIComponent(url.pathname);
    } catch {
      return new Response('Bad Request', { status: 400 });
    }

    // www.meteostat.net → meteostat.net
    if (url.hostname.startsWith('www.')) {
      url.hostname = url.hostname.slice(4);
      return redirect(url, 301);
    }

    // Former docs site (Docusaurus on dev.meteostat.net) → /docs
    if (url.hostname === 'dev.meteostat.net') {
      return redirect(`${SITE_URL}${devSiteRedirect(url.pathname)}${url.search}`, 301);
    }

    // English-only docs live outside the locale prefix
    if (DOCS_PATH.test(url.pathname)) return handleContent(request, env, url);

    // Former blog (/blog/…, /de/blog/…) → closest docs page, in one hop
    const formerBlog = url.pathname.match(FORMER_BLOG);
    if (formerBlog) {
      const target = blogRedirect(formerBlog[2] ?? '');
      // App pages need a locale: keep the one from the URL, otherwise negotiate (still one hop)
      if (target !== '/') return redirect(new URL(target, url), 301);
      if (formerBlog[1]) return redirect(new URL(`/${formerBlog[1]}/`, url), 301);
      return redirect(new URL(`/${negotiateLocale(request)}/`, url), 302, { vary: 'Accept-Language' });
    }

    // Files (anything with an extension) are served as-is
    if (/\.[a-z0-9]+$/i.test(url.pathname)) {
      return env.ASSETS.fetch(request);
    }

    // Strip trailing slashes, except for locale home pages (/en/)
    if (url.pathname.length > 1 && url.pathname.endsWith('/') && !/^\/[a-z]{2}\/$/.test(url.pathname)) {
      url.pathname = url.pathname.replace(/\/+$/, '') || '/';
      return redirect(url, 301);
    }

    const [, first = '', ...rest] = url.pathname.split('/');

    // No locale prefix → redirect by Accept-Language (302, since it depends on the visitor)
    if (!SUPPORTED_LOCALES.includes(first)) {
      const locale = negotiateLocale(request);
      const path = url.pathname === '/' ? '/' : url.pathname;
      return redirect(new URL(`/${locale}${path}${url.search}`, url), 302, { vary: 'Accept-Language' });
    }

    // /en → /en/
    if (rest.length === 0) {
      url.pathname = `/${first}/`;
      return redirect(url, 301);
    }

    const locale = first;
    const path = '/' + rest.join('/');
    const page = await resolvePage(locale, path === '/' ? '/' : path, url);

    if (page instanceof Response) return page;
    return renderShell(env, url, page, request.method === 'HEAD');
  }
} satisfies ExportedHandler<Env>;
