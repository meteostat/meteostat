import type { PageModule } from '@content/types.ts';
import { safeDecode } from '~/utils/url';

/** One lazy chunk per Markdown page */
const docs = import.meta.glob<PageModule>(['/docs/**/*.md', '!/docs/**/_*/**', '!/docs/README.md'], {
  import: 'default'
});

/**
 * Loaded pages. Pre-rendering (SSG) and hydration both need the page synchronously during the
 * first render, so the current page is preloaded before render/mount (preloadContent).
 */
const cache = new Map<string, PageModule>();

export const cachedPage = (file: string): PageModule | null => cache.get(file) ?? null;

export async function loadPage(file: string): Promise<PageModule> {
  const hit = cache.get(file);
  if (hit) return hit;
  const loader = docs[`/${file}`];
  if (!loader) throw new Error(`No page module for ${file}`);
  const page = await loader();
  cache.set(file, page);
  return page;
}

/** Load the Markdown chunk behind a docs URL, if any */
export async function preloadContent(path: string): Promise<void> {
  const clean = safeDecode(path).replace(/\/+$/, '');
  if (clean === '/docs' || clean.startsWith('/docs/')) {
    const { default: manifest } = await import('virtual:content/docs');
    const doc = manifest.docs[clean];
    if (doc) await loadPage(doc.file);
  }
}
