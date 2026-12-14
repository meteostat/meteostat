/**
 * SSG entry: renders the docs to static HTML at build time.
 * Built with `vite build --ssr src/entry-server.ts` and driven by scripts/ssg.ts.
 */
import { renderToString } from 'vue/server-renderer';
import { createMemoryHistory } from 'vue-router';
import { createHead, renderSSRHead } from '@unhead/vue/server';
import docs from 'virtual:content/docs';
import { createMeteostatApp } from './app';
import { initLocales } from './i18n/path';
import { preloadContent } from './docs/pages';

export interface SsgRoute {
  /** URL path to render */
  path: string;
  /** Output file in dist/ */
  file: string;
}

/** /docs/python/api/meteostat.Point → docs/python/api/meteostat.Point.html, /docs → docs.html */
const fileOf = (path: string) => `${path.slice(1)}.html`;

/** Every pre-rendered page, including the 404 page the edge worker serves for unknown paths */
export function routes(): SsgRoute[] {
  const paths = Object.keys(docs.docs);
  return [
    ...paths.map((path) => ({ path, file: fileOf(path) })),
    // Underscore paths never collide with content (the worker answers /…/_* with 404)
    { path: '/docs/__not-found__', file: 'docs/_404.html' }
  ];
}

export interface Rendered {
  html: string;
  head: { headTags: string; htmlAttrs: string; bodyAttrs: string; bodyTagsOpen: string; bodyTags: string };
  /** Modules used while rendering (for CSS/JS preload links via the SSR manifest) */
  modules: Set<string>;
  /** Teleported markup by target (e.g. the docs search modal's anchors in <body>) */
  teleports: Record<string, string>;
}

export async function render(path: string): Promise<Rendered> {
  initLocales('en', path);
  const head = createHead();
  const { app, router } = await createMeteostatApp({ locale: 'en', history: createMemoryHistory(), head });

  await router.push(path);
  await router.isReady();
  await preloadContent(path);

  const ctx: { modules?: Set<string>; teleports?: Record<string, string> } = {};
  const html = await renderToString(app, ctx);
  return { html, head: renderSSRHead(head), modules: ctx.modules ?? new Set(), teleports: ctx.teleports ?? {} };
}
