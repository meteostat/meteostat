/**
 * Browser entry. Docs pages are pre-rendered at build time (SSG, scripts/ssg.ts) and
 * hydrated here; all other pages are rendered client-side.
 */
import { createWebHistory } from 'vue-router';
import { createHead } from '@unhead/vue/client';
import { createMeteostatApp } from './app';
import { extractLocaleFromPath, SUPPORTED_LOCALES } from './i18n';
import { activatePreferredLocale, initLocales, isEnglishOnlyPath, loadedLocale } from './i18n/path';
import { preloadContent } from './docs/pages';
import { devSiteRedirect } from './seo/redirects';
import { SITE_URL } from './seo/meta';
import './style/default.scss';

/** Registers the data-bs-* attributes as well */
const useBootstrap = async () => {
  const [Collapse, Offcanvas, Modal, Alert, Dropdown, Tooltip] = await Promise.all([
    import('bootstrap/js/dist/collapse.js'),
    import('bootstrap/js/dist/offcanvas.js'),
    import('bootstrap/js/dist/modal.js'),
    import('bootstrap/js/dist/alert.js'),
    import('bootstrap/js/dist/dropdown.js'),
    import('bootstrap/js/dist/tooltip.js')
  ]);
  return { Collapse, Offcanvas, Modal, Alert, Dropdown, Tooltip };
};

async function bootstrap(): Promise<void> {
  const { pathname, search, hash } = window.location;

  // Former docs site: the worker, which browsers usually bypass, answers these with a 301
  if (window.location.hostname === 'dev.meteostat.net') {
    const target = new URL(devSiteRedirect(pathname), SITE_URL);
    target.search = search;
    target.hash ||= hash;
    window.location.replace(target);
    return;
  }

  // Loads while the app is created
  const bootstrapJs = useBootstrap();

  const englishOnly = isEnglishOnlyPath(pathname);

  // The docs are English-only; every other URL carries a locale prefix (/station/10637 -> /en/station/10637)
  const locale = englishOnly ? 'en' : extractLocaleFromPath(pathname);
  const [, firstSegment] = pathname.split('/');
  if (!englishOnly && !SUPPORTED_LOCALES.includes(firstSegment)) {
    const path = pathname === '/' ? '/' : pathname;
    window.history.replaceState(null, '', `/${locale}${path}${search}${hash}`);
  }
  initLocales(locale, pathname);

  // Pre-rendered pages (docs) carry data-ssg on #app and are hydrated instead of re-rendered
  const hydrate = document.getElementById('app')?.hasAttribute('data-ssg') ?? false;

  // Head tags injected at build time or by the edge worker are marked with data-edge.
  // Remove them so unhead is the single owner of <head> once the app runs.
  document.head.querySelectorAll('[data-edge]').forEach((el) => el.remove());

  const { app, router } = await createMeteostatApp({
    locale,
    history: createWebHistory('/'),
    head: createHead(),
    hydrate
  });

  // i18n messages are loaded once per page load: crossing into another locale is a full navigation
  router.beforeEach((to) => {
    // The docs are English-only, so their chrome needs the English messages
    const target = (to.params.locale as string | undefined) ?? (isEnglishOnlyPath(to.path) ? 'en' : undefined);
    if (target && target !== loadedLocale()) {
      window.location.assign(to.fullPath);
      return false;
    }
    return true;
  });

  // Set loading state before each route
  router.beforeEach((to, from) => {
    if (to.path === from.path && to.hash !== from.hash) return;
    // Docs pages render their own skeletons; no full-screen spinner between them
    if (isEnglishOnlyPath(to.path) && isEnglishOnlyPath(from.path)) return;
    // Set loading state
    app.config.globalProperties.$loading('router');
    // Reset page state (scrolling is handled by scrollBehavior)
    // Same page (e.g. a filter in the URL): keep the focus in the field the visitor is typing in
    if (to.path !== from.path) (document?.activeElement as HTMLElement)?.blur();
  });
  // A route that fails to load (e.g. its code chunk is gone after a deploy) must not leave
  // the loading state on; a fresh page load fetches the current chunks
  router.onError((error, to) => {
    app.config.globalProperties.$loaded('router');
    if (/dynamically imported module|Importing a module script failed/i.test(String(error))) {
      window.location.assign(to.fullPath);
    }
  });

  router.afterEach(async (to: Record<string, any>, from: Record<string, any>) => {
    // Remove loading state
    app.config.globalProperties.$loaded('router');
    // Exclude replace navigations
    if (
      to.fullPath === from.fullPath ||
      (to.path === from.path && to.hash !== from.hash) ||
      // Filters of the stations, changed with every letter
      (to.name === 'Stations' && to.path === from.path)
    ) {
      return true;
    }
    // Track page view. Docs pages set a meaningful document.title once their
    // content has loaded; app routes are tracked by route name.
    const track = () => {
      window._paq?.push(['setCustomUrl', location.pathname + location.search]);
      window._paq?.push(['setDocumentTitle', isEnglishOnlyPath(to.path) ? document.title : to.name]);
      window._paq?.push(['trackPageView']);
    };
    if (isEnglishOnlyPath(to.path)) setTimeout(track, 400);
    else track();
  });

  app.config.globalProperties.$bs = await bootstrapJs;
  await router.isReady();
  // The page's Markdown chunk must be loaded before hydration, so the first client render matches the HTML
  if (englishOnly) await preloadContent(router.currentRoute.value.path);
  app.mount('#app');

  // App links inside the docs point to the visitor's locale (the SSG markup uses English)
  activatePreferredLocale();
}

bootstrap();
