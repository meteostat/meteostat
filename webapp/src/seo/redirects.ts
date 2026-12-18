/**
 * Legacy URL redirects. Framework-free: used by the edge worker, the router and tests.
 *
 *  - dev.meteostat.net/<path>          → /docs/<path> (Docusaurus, .html stripped)
 *  - former cookbook (docs and blog)   → docs cookbook / Python docs
 *  - former blog (/blog, /{locale}/blog) → the closest docs page
 *  - VuePress-era paths (meteostat.github.io) → their current equivalents
 *  - removed docs pages (/docs/…)       → their replacements
 */

/** Docs pages that were removed (path without /docs prefix) → their replacement */
export const DOCS_REDIRECTS: Record<string, string> = {
  // The MCP section replaced the AI overview, the RapidAPI MCP page and the CLI skill
  '/ai': '/mcp',
  '/api/mcp': '/mcp',
  '/cli/skill': '/mcp',
  // Meteostat Python 2.3 replaced the ms.stations.* methods with top-level functions
  '/python/api/meteostat.stations.meta': '/python/api/meteostat.station-function',
  '/python/api/meteostat.stations.nearby': '/python/api/meteostat.nearby',
  '/python/api/meteostat.stations.inventory': '/python/api/meteostat.inventory-function'
};

/** Target for a removed docs page (pathname including /docs), or undefined if it wasn't removed */
export function docsRedirect(pathname: string): string | undefined {
  const target = DOCS_REDIRECTS[pathname.replace(/^\/docs(?=\/)/, '').replace(/\/+$/, '')];
  return target ? `/docs${target}` : undefined;
}

/** Former cookbook pages (dev.meteostat.net/cookbook/…) */
export const COOKBOOK_REDIRECTS: Record<string, string> = {
  '/cookbook': '/docs/cookbook',
  '/cookbook/python': '/docs/cookbook',
  '/cookbook/data': '/docs/cookbook',
  '/cookbook/python/location-input': '/docs/python/timeseries#location-input',
  '/cookbook/python/merging-time-series': '/docs/python/timeseries#merging',
  '/cookbook/python/dwd-climate-data': '/docs/cookbook/dwd-climate-data',
  '/cookbook/data/germany-tmax-heatmap': '/docs/cookbook/germany-temperature-heatmap'
};

/** Former blog posts (meteostat.net/{locale}/blog/<slug> and /blog/<slug>) → closest current page */
export const BLOG_REDIRECTS: Record<string, string> = {
  // Cookbook recipes that lived in the blog for a while
  'python-location-input': '/docs/python/timeseries#location-input',
  'merging-time-series-python': '/docs/python/timeseries#merging',
  'dwd-climate-data-python': '/docs/cookbook/dwd-climate-data',
  'germany-temperature-heatmap': '/docs/cookbook/germany-temperature-heatmap',
  // Posts from the former CMS blog (2020–2021)
  'analyze-historical-weather-data-python': '/docs/python',
  'python-library-stable-release': '/docs/python',
  'obtain-weather-data-any-location-python': '/docs/python/points',
  'open-directory-weather-stations': '/docs/data/weather-stations',
  'introduction-meteostat-rapidapi': '/docs/api',
  'meteostat-joins-rapidapi': '/docs/api',
  'shutdown-api-version-1': '/docs/api',
  'relaunching-web-app-cloudflare-workers': '/docs',
  'new-chapter-meteostat': '/docs',
  'climate-data-for-everyone': '/',
  'mild-winter-europe': '/'
};

/**
 * Target for a former blog URL, given the path after /blog ('' for the index, '/<slug>',
 * '/tag/<tag>', '/rss.xml', …). Unknown posts and all tag pages go to the docs.
 */
export function blogRedirect(rest: string): string {
  const clean = rest.replace(/\/+$/, '');
  const slug = clean.match(/^\/([\w-]+)$/)?.[1];
  if (slug && BLOG_REDIRECTS[slug]) return BLOG_REDIRECTS[slug];
  if (clean === '/tag/cookbook') return '/docs/cookbook';
  return '/docs';
}

/** VuePress-era docs (before Docusaurus) → current docs paths (without /docs prefix) */
const LEGACY_PATHS: Record<string, string> = {
  '/guide': '',
  // Docusaurus overview, now the docs landing page
  '/overview': '',
  '/sources': '/providers',
  '/bulk': '/data/bulk',
  '/bulk/hourly': '/data/bulk/hourly',
  '/bulk/daily': '/data/bulk/daily',
  '/bulk/monthly': '/data/bulk/monthly',
  '/bulk/normals': '/data/bulk',
  '/bulk/stations': '/data/weather-stations',
  '/python/hourly': '/python/timeseries/hourly',
  '/python/daily': '/python/timeseries/daily',
  '/python/monthly': '/python/timeseries/monthly',
  '/python/point': '/python/points',
  '/python/api/hourly': '/python/api/meteostat.hourly',
  '/python/api/daily': '/python/api/meteostat.daily',
  '/python/api/monthly': '/python/api/meteostat.monthly',
  '/python/api/normals': '/python/api/meteostat.normals',
  '/python/api/point': '/python/api/meteostat.Point',
  '/python/api/units': '/python/api/meteostat.UnitSystem',
  '/python/api/stations': '/python/api/meteostat.stations',
  '/python/api/stations/nearby': '/python/api/meteostat.nearby',
  '/python/api/stations/inventory': '/python/api/meteostat.inventory-function',
  '/python/api/timeseries': '/python/api/meteostat.TimeSeries',
  '/python/api/timeseries/fetch': '/python/api/meteostat.TimeSeries.fetch',
  '/python/api/timeseries/count': '/python/api/meteostat.TimeSeries.count',
  '/python/api/timeseries/interpolate': '/python/api/meteostat.interpolate'
};

const LEGACY_PREFIXES: [string, string][] = [
  ['/python/api/normals/', '/python/api/meteostat.normals'],
  ['/python/api/stations/', '/python/api/meteostat.stations'],
  ['/python/api/timeseries/', '/python/api/meteostat.TimeSeries']
];

/** Former docs pages that are now app pages (dev.meteostat.net path → app path without locale) */
export const APP_PAGES: Record<string, string> = {
  // Duplicated the app's donate page (now the Sponsor page)
  '/donate': '/sponsor'
};

/** Files that moved under /docs */
const FILES = new Set(['/parameters.json', '/providers.json', '/context7.json', '/llms.txt']);

/**
 * Target for a dev.meteostat.net path (no query/hash), e.g.
 * /formats.html → /docs/formats, /cookbook/data → /docs/cookbook
 */
export function devSiteRedirect(pathname: string): string {
  let p = decodeURIComponent(pathname)
    .replace(/\/index\.html$/, '')
    .replace(/\.html$/, '')
    .replace(/\/+$/, '');
  if (p === '' || p === '/search' || p === '/markdown-page') return '/docs';
  if (FILES.has(p)) return `/docs${p}`;
  if (p.startsWith('/changelog/')) return `/docs${p}`;
  // Docusaurus tag pages only listed cookbook recipes
  if (p === '/tags' || p.startsWith('/tags/')) return '/docs/cookbook';
  if (COOKBOOK_REDIRECTS[p]) return COOKBOOK_REDIRECTS[p];
  if (APP_PAGES[p]) return APP_PAGES[p];
  if (LEGACY_PATHS[p] !== undefined) p = LEGACY_PATHS[p];
  else {
    const prefix = LEGACY_PREFIXES.find(([from]) => p.startsWith(from));
    if (prefix) p = prefix[1];
  }
  return `/docs${DOCS_REDIRECTS[p] ?? p}`;
}
