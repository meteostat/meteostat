/**
 * Search index: one MiniSearch document per page intro and per h2/h3 section,
 * across all docs. Serialised at build time, lazy-loaded by the search modal.
 */
import MiniSearch from 'minisearch';
import type { DocsCollection } from './collections/docs.ts';
import type { RenderResult } from './markdown.ts';
import { SEARCH_FIELDS, SEARCH_STORE_FIELDS, type DocMeta, type SearchDocument } from './types.ts';

const snippet = (text: string, max = 160) =>
  text.length > max ? text.slice(0, max).replace(/\s+\S*$/, '') + '…' : text;

export function buildSearchIndex(
  docs: DocsCollection,
  meta: Record<string, DocMeta>,
  docsRendered: Map<string, RenderResult>
): string {
  const documents: SearchDocument[] = [];
  const sectionLabel = new Map(docs.sections.map((s) => [s.id, s.label]));

  for (const [route, m] of Object.entries(meta)) {
    const rendered = docsRendered.get(route);
    if (!rendered) continue;
    const trail = [sectionLabel.get(m.section), ...m.breadcrumbs.slice(1).map((c) => c.label)].filter(Boolean);
    const path = [...new Set([...trail, m.heading])].join(' › ');
    rendered.sections.forEach((section, i) => {
      documents.push({
        id: `${route}#${section.id ?? ''}${i}`,
        url: section.id ? `${route}#${section.id}` : route,
        title: section.title ?? m.heading,
        page: m.heading,
        path,
        text: section.text,
        excerpt: snippet(section.text || m.description)
      });
    });
  }

  const index = new MiniSearch<SearchDocument>({ fields: SEARCH_FIELDS, storeFields: SEARCH_STORE_FIELDS });
  index.addAll(documents);
  return JSON.stringify(index);
}
