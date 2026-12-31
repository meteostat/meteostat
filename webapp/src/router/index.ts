import type { RouteRecordRaw } from 'vue-router';
import { RouterView } from 'vue-router';
import { SUPPORTED_LOCALES } from '~/i18n/locales';
import { docsRoutes } from '~/docs/routes';
import { blogRedirect } from '~/seo/redirects';
import { localePath } from '~/i18n/path';
import { isHistoryQuery, LOCATION_TABS, tabOf } from '~/seo/tabs';
import { API } from '~/utils/meteostat';

/**
 * Routes. Router base is `/`:
 *
 *  - /:locale/…   the localized app (stations, places, sponsor, …)
 *  - /docs/…      English-only documentation
 *  - /blog/…      former blog: redirects to the docs (the worker answers with 301s)
 *
 * Keep in sync with worker/index.ts.
 */

/** Resolve old place URLs (/place/:country/:slug) to /place/:geonameid */
async function resolveLegacyPlace(to: any) {
  try {
    const { country, id } = to.params;
    const url = `${API}/app/places/legacy?country=${encodeURIComponent(country)}&id=${encodeURIComponent(id)}`;
    const response = await fetch(url);
    const { data } = await response.json();
    if (data?.id) {
      return { name: 'Place', params: { locale: to.params.locale, id: data.id }, query: to.query, replace: true };
    }
  } catch {
    // Fall through to 404
  }
  return {
    name: 'LocalizedNotFound',
    params: { locale: to.params.locale, pathMatch: to.path.split('/').slice(2) },
    replace: true
  };
}

/** Former blog URL → closest docs page (src/seo/redirects.ts) */
function formerBlog(rest: string | string[] | undefined) {
  const path = ([] as string[]).concat(rest ?? []).join('/');
  const target = blogRedirect(path ? `/${path}` : '');
  // App pages need the locale prefix client-side (the worker redirects '/' by Accept-Language)
  return target === '/' ? localePath('/') : target;
}

/** Tabs of station and place pages except for the overview, which has no path of its own */
const TAB_PATHS = LOCATION_TABS.filter((tab) => tab !== 'overview').join('|');

/** Links to a date range or the table from before there were tabs (/station/10637?t=…) open the history */
function openHistory(to: any) {
  if (tabOf(to.params.tab) === 'overview' && isHistoryQuery(to.query)) {
    const { name, params, query, hash } = to;
    return { name, params: { ...params, tab: 'history' }, query, hash, replace: true };
  }
}

const appRoutes: RouteRecordRaw[] = [
  {
    path: '',
    name: 'Home',
    component: (): Promise<any> => import('~/views/Home.vue')
  },
  {
    // Former localized blog URLs (the worker answers these with a 301)
    path: 'blog/:rest(.*)*',
    name: 'LocalizedBlog',
    redirect: (to) => formerBlog(to.params.rest)
  },
  {
    path: `station/:id/:tab(${TAB_PATHS})?`,
    name: 'Station',
    component: (): Promise<any> => import('~/views/Station.vue'),
    beforeEnter: openHistory
  },
  {
    // GeoNames ID
    path: `place/:id(\\d+)/:tab(${TAB_PATHS})?`,
    name: 'Place',
    component: (): Promise<any> => import('~/views/Place.vue'),
    beforeEnter: openHistory
  },
  {
    // Old index: /place/de/friedberg
    path: 'place/:country([a-zA-Z]{2})/:id',
    name: 'PlaceLegacyCountry',
    component: (): Promise<any> => import('~/views/NotFound.vue'),
    beforeEnter: resolveLegacyPlace
  },
  {
    path: 'station/:id/climate',
    name: 'StationClimate',
    redirect: (to) => ({ name: 'Station', params: { id: to.params.id } })
  },
  {
    path: 'maps',
    name: 'Maps',
    component: (): Promise<any> => import('~/views/Maps.vue')
  },
  {
    path: 'sponsor',
    name: 'Sponsor',
    component: (): Promise<any> => import('~/views/Sponsor.vue')
  },
  {
    // Merged into the Sponsor page (the worker answers these with a 301)
    path: ':page(donate|patrons)',
    name: 'FormerSponsor',
    redirect: (to) => ({ name: 'Sponsor', params: { locale: to.params.locale }, query: to.query, hash: to.hash })
  },
  {
    path: 'about',
    name: 'About',
    component: (): Promise<any> => import('~/views/About.vue')
  },
  {
    path: 'support',
    name: 'Support',
    component: (): Promise<any> => import('~/views/Support.vue')
  },
  {
    // Imprint and privacy policy moved to the docs (the worker answers these with a 301)
    path: ':page(legal|privacy)',
    name: 'Legal',
    redirect: (to) => `/docs/${to.params.page === 'legal' ? 'imprint' : to.params.page}`
  },
  {
    path: ':pathMatch(.*)*',
    name: 'LocalizedNotFound',
    component: (): Promise<any> => import('~/views/NotFound.vue')
  }
];

const routes: RouteRecordRaw[] = [
  {
    path: `/:locale(${SUPPORTED_LOCALES.join('|')})`,
    component: RouterView,
    children: appRoutes
  },
  docsRoutes,
  {
    // Former blog (the worker answers these with a 301)
    path: '/blog/:rest(.*)*',
    name: 'Blog',
    redirect: (to) => formerBlog(to.params.rest)
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: (): Promise<any> => import('~/views/NotFound.vue')
  }
];

export default routes;
