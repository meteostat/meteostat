import type { RouteRecordRaw } from 'vue-router';
import { docsRedirect } from '~/seo/redirects';

/**
 * /docs routes. A single catch-all child keeps the docs manifest out of the
 * main bundle: DocPage looks the route up lazily and renders the docs 404 for unknown paths.
 */
export const docsRoutes: RouteRecordRaw = {
  path: '/docs',
  component: () => import('./DocsLayout.vue'),
  children: [
    // The landing page is a regular doc (docs/overview.md, slug /)
    { path: '', name: 'DocsIndex', component: () => import('./DocPage.vue') },
    {
      path: ':path(.*)*',
      name: 'Doc',
      component: () => import('./DocPage.vue'),
      // Removed pages (the worker, which browsers usually bypass, answers these with a 301)
      beforeEnter: (to) => {
        const path = docsRedirect(to.path);
        return path ? { path, query: to.query, hash: to.hash } : true;
      }
    }
  ]
};
