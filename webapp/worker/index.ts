/**
 * Meteostat edge worker
 *
 * Serves the Vite SPA from Workers Static Assets and pre-renders what crawlers
 * that don't execute JavaScript need (search engines, link previews, AI crawlers):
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
  dashboardTitle,
  stationName,
  stationDescription,
  placeDescription,
  mapsTitle,
  mapsDescription,
  localizedUrl,
  alternateLinks,
  SITE_URL
} from '../src/seo/meta';
import metaLabels from '../src/components/panels/Meta.i18n.json';
import { devSiteRedirect, blogRedirect, docsRedirect } from '../src/seo/redirects';
import { decodePlacemark, isPlacemark } from '../src/utils/placemarks';

interface Env {
  ASSETS: Fetcher;
  /** Meteostat API base URL (wrangler.jsonc vars; overridable for testing) */
  API_BASE?: string;
  /** Search and places API base URL (GeoNames places) */
  PLACES_API_BASE?: string;
}

const DEFAULT_API = 'https://d.meteostat.net';
let API = DEFAULT_API;
const DEFAULT_PLACES_API = 'https://api.meteostat.net';
let PLACES_API = DEFAULT_PLACES_API;
const API_TIMEOUT_MS = 4000;
const API_CACHE_TTL = 60 * 60 * 24; // 1 day at the edge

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
async function api<T>(path: string, base: string = API): Promise<ApiResult<T>> {
  try {
    const response = await fetch(`${base}${path}`, {
      headers: { origin: SITE_URL },
      cf: { cacheTtl: API_CACHE_TTL, cacheEverything: true },
      signal: AbortSignal.timeout(API_TIMEOUT_MS)
    });
    if (response.status === 404) return { ok: true, data: null };
    if (!response.ok) return { ok: false };
    const json = (await response.json()) as { data?: unknown };
    // Unknown stations return null, unknown places return []
    const data = json?.data && !Array.isArray(json.data) ? (json.data as T) : null;
    return { ok: true, data };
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
  name: Record<string, string>;
  country: string;
  region: string | null;
  identifier?: { national?: string; wmo?: string; icao?: string };
  location: { latitude: number; longitude: number; elevation: number | null };
  timezone: string;
  inventory?: Record<string, { start: string | number | null; end: string | number | null }>;
}

async function stationPage(locale: string, id: string): Promise<PageMeta> {
  const path = `/station/${id}`;
  const result = await api<Station>(`/app/proxy/stations/meta?id=${encodeURIComponent(id)}`);
  if (!result.ok) return defaultPage(locale, path, true);
  const station = result.data;
  if (!station?.id) return notFound(locale);

  const name = stationName(station.name, locale);
  const description = stationDescription(name, station.country, locale);
  const l = labels(locale);
  const range = (key: string) => {
    const r = station.inventory?.[key];
    return r?.start && r?.end ? `${r.start} – ${r.end}` : null;
  };

  return {
    status: 200,
    locale,
    title: dashboardTitle(name, locale),
    description,
    canonicalPath: path,
    translated: true,
    body:
      `<h1>${esc(name)}</h1><p>${esc(description)}</p>` +
      factList([
        [l.country, station.country],
        [l.region, station.region],
        [l.elevation, station.location?.elevation != null ? `${station.location.elevation} m` : null],
        [l.timezone, station.timezone],
        [l.coordinates, station.location ? `${station.location.latitude}, ${station.location.longitude}` : null]
      ]) +
      `<h2>${esc(l.stationIdentifiers)}</h2>` +
      factList([
        ['Meteostat', station.id],
        [l.national, station.identifier?.national],
        ['WMO', station.identifier?.wmo],
        ['ICAO', station.identifier?.icao]
      ]) +
      `<h2>${esc(l.inventory)}</h2>` +
      factList([
        [l.hourly, range('hourly')],
        [l.daily, range('daily')]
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

async function placePage(locale: string, id: string): Promise<PageMeta> {
  const path = `/place/${id}`;
  const result = await api<Place>(`/app/places/${encodeURIComponent(id)}?lang=${locale}`, PLACES_API);
  if (!result.ok) return defaultPage(locale, path, true);
  const place = result.data;
  if (!place?.id) return notFound(locale);

  const description = placeDescription(place.name, place.country, locale);
  const l = labels(locale);

  return {
    status: 200,
    locale,
    title: dashboardTitle(place.name, locale),
    description,
    canonicalPath: `/place/${place.id}`,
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

/**
 * Old place URLs → 301 to /place/:geonameid
 *
 *  - /place/:country/:slug → its GeoNames place
 *  - /place/:placemark: encoded coordinates → nearest place
 */
async function legacyPlaceRedirect(
  locale: string,
  url: URL,
  legacy: { country: string; id: string } | { placemark: string }
): Promise<Response | PageMeta> {
  let path: string;
  if ('placemark' in legacy) {
    if (!isPlacemark(legacy.placemark)) return notFound(locale);
    const [lat, lon] = decodePlacemark(legacy.placemark);
    path = `/app/places/nearest?lat=${lat}&lon=${lon}`;
  } else {
    path = `/app/places/legacy?country=${encodeURIComponent(legacy.country)}&id=${encodeURIComponent(legacy.id)}`;
  }
  const result = await api<{ id: string }>(path, PLACES_API);
  // API unavailable: serve the shell (the SPA router resolves it), but never declare the legacy URL canonical
  if (!result.ok) return { ...defaultPage(locale, '', false), canonicalPath: undefined };
  if (!result.data?.id) return notFound(locale);
  return redirect(new URL(`/${locale}/place/${result.data.id}${url.search}`, url), 301);
}

async function resolvePage(locale: string, path: string, url: URL): Promise<Response | PageMeta> {
  if (path === '/') return defaultPage(locale, '', true);
  if (TRANSLATED_STATIC_PAGES.has(path)) return defaultPage(locale, path, true);
  if (path === '/maps') {
    return { ...defaultPage(locale, path, true), title: mapsTitle(locale), description: mapsDescription(locale) };
  }
  if (LEGAL_PAGES[path]) return redirect(new URL(LEGAL_PAGES[path], url), 301);
  if (MOVED_PAGES[path]) return redirect(new URL(`/${locale}${MOVED_PAGES[path]}${url.search}`, url), 301);

  const segments = path.slice(1).split('/').map(decodeURIComponent);
  const [section, a, b] = segments;
  const n = segments.length;

  if (section === 'station' && n === 2) return stationPage(locale, a);
  if (section === 'station' && n === 3 && b === 'climate') {
    return redirect(new URL(`/${locale}/station/${encodeURIComponent(a)}${url.search}`, url), 301);
  }
  if (section === 'place' && n === 2 && /^\d+$/.test(a)) return placePage(locale, a);
  if (section === 'place' && n === 3 && b !== 'climate') return legacyPlaceRedirect(locale, url, { country: a, id: b });
  if (section === 'place' && (n === 2 || (n === 3 && b === 'climate'))) {
    return legacyPlaceRedirect(locale, url, { placemark: a });
  }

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
    PLACES_API = env.PLACES_API_BASE || DEFAULT_PLACES_API;
    const url = new URL(request.url);

    if (request.method !== 'GET' && request.method !== 'HEAD') {
      return env.ASSETS.fetch(request);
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
