import type { RouteRecordRaw } from 'vue-router';
import { RouterView } from 'vue-router';
import { SUPPORTED_LOCALES } from '~/i18n/locales';
import { docsRoutes } from '~/docs/routes';
import { blogRedirect } from '~/seo/redirects';
import { localePath } from '~/i18n/path';
import { decodePlacemark, isPlacemark } from '~/utils/placemarks';

/**
 * Routes. Router base is `/`:
 *
 *  - /:locale/…   the localized app (stations, places, sponsor, …)
 *  - /docs/…      English-only documentation
 *  - /blog/…      former blog: redirects to the docs (the worker answers with 301s)
 *
 * Keep in sync with worker/index.ts.
 */

const PLACES_API = import.meta.env.VITE_PLACES_API || 'https://api.meteostat.net';

/**
 * Resolve old place URLs to /place/:geonameid:
 *
 *  - /place/:country/:slug  → its GeoNames place
 *  - /place/:placemark      (encoded coordinates) → nearest place
 */
async function resolveLegacyPlace(to: any) {
  try {
    const { country, id } = to.params;
    let url: string;
    if (country) {
      url = `${PLACES_API}/app/places/legacy?country=${encodeURIComponent(country)}&id=${encodeURIComponent(id)}`;
    } else {
      if (!isPlacemark(String(id))) throw new Error('Invalid placemark');
      const [lat, lon] = decodePlacemark(String(id));
      url = `${PLACES_API}/app/places/nearest?lat=${lat}&lon=${lon}`;
    }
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
    path: 'station/:id',
    name: 'Station',
    component: (): Promise<any> => import('~/views/Station.vue')
  },
  {
    // GeoNames ID
    path: 'place/:id(\\d+)',
    name: 'Place',
    component: (): Promise<any> => import('~/views/Place.vue')
  },
  {
    // Old index: /place/de/friedberg
    path: 'place/:country([a-zA-Z]{2})/:id',
    name: 'PlaceLegacyCountry',
    component: (): Promise<any> => import('~/views/NotFound.vue'),
    beforeEnter: resolveLegacyPlace
  },
  {
    path: 'place/:id',
    name: 'PlaceLegacy',
    component: (): Promise<any> => import('~/views/NotFound.vue'),
    beforeEnter: resolveLegacyPlace
  },
  {
    path: 'station/:id/climate',
    name: 'StationClimate',
    redirect: (to) => ({ name: 'Station', params: { id: to.params.id } })
  },
  {
    path: 'place/:id/climate',
    name: 'PlaceClimate',
    redirect: (to) => ({ name: 'PlaceLegacy', params: { id: to.params.id } })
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
