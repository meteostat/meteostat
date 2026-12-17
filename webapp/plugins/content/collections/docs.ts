/**
 * Docs collection: Docusaurus-compatible ids, slugs and sidebars.
 */
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import matter from 'gray-matter';
import type { Crumb, DocMeta, Section, SidebarConfigItem, SidebarItem, SidebarsConfig } from '../types.ts';

export const DOCS_BASE = '/docs';
const EDIT_BASE = 'https://github.com/meteostat/meteostat/edit/main/webapp/';

export interface DocEntry {
  /** Docusaurus doc id, e.g. python/timeseries/hourly or data-bulk-overview */
  id: string;
  /** Frontmatter id (short form, used by _category_.json links) */
  shortId: string;
  abs: string;
  /** Path relative to docs/ */
  rel: string;
  dir: string;
  route: string;
  frontmatter: Record<string, any>;
  body: string;
  h1?: string;
  label: string;
  position?: number;
}

interface CategoryConfig {
  label?: string;
  position?: number;
  collapsed?: boolean;
  link?: { type: 'doc'; id: string } | { type: 'generated-index' };
}

export interface DocsCollection {
  root: string;
  entries: DocEntry[];
  byRoute: Map<string, DocEntry>;
  byFile: Map<string, DocEntry>;
  sections: Section[];
  meta: Map<string, DocMeta>;
  /** route → sidebar items whose parent "owns" the page (for ::doc-cards) */
  cardItems: Map<string, SidebarItem[]>;
  errors: string[];
}

const FIRST_H1 = /^#\s+(.+?)\s*(?:\{#[\w-]+\})?\s*$/m;

function scan(root: string, dir = ''): string[] {
  return fs.readdirSync(path.join(root, dir), { withFileTypes: true }).flatMap((e) => {
    if (e.name.startsWith('_') || e.name.startsWith('.')) return [];
    const rel = path.posix.join(dir, e.name);
    if (e.isDirectory()) return scan(root, rel);
    if (!/\.mdx?$/.test(e.name) || (dir === '' && e.name === 'README.md')) return [];
    return [rel];
  });
}

/** First H1 outside code fences */
function firstH1(body: string): string | undefined {
  const withoutCode = body.replace(/^(```|~~~)[\s\S]*?^\1/gm, '');
  return withoutCode.match(FIRST_H1)?.[1].trim();
}

function routeOf(rel: string, fm: Record<string, any>): string {
  const dir = path.posix.dirname(rel) === '.' ? '' : path.posix.dirname(rel);
  const base = path.posix.basename(rel).replace(/\.mdx?$/, '');
  let slug: string;
  if (typeof fm.slug === 'string' && fm.slug.startsWith('/')) slug = fm.slug;
  else if (typeof fm.slug === 'string') slug = `/${path.posix.join(dir, fm.slug)}`;
  else if (base === 'index' || base === 'README') slug = `/${dir}`;
  else slug = `/${path.posix.join(dir, base)}`;
  slug = slug.replace(/\/+$/, '');
  return `${DOCS_BASE}${slug}`;
}

function readCategory(root: string, dir: string): CategoryConfig {
  const file = path.join(root, dir, '_category_.json');
  return fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, 'utf8')) : {};
}

export async function loadSidebars(root: string): Promise<SidebarsConfig> {
  // Node ≥ 22.18 strips types natively; the query defeats the module cache in dev
  const url = pathToFileURL(path.join(root, 'sidebars.ts')).href + `?t=${Date.now()}`;
  return (await import(url)).default as SidebarsConfig;
}

export async function loadDocs(root: string, projectRoot: string): Promise<DocsCollection> {
  const errors: string[] = [];
  const entries: DocEntry[] = scan(root).map((rel) => {
    const abs = path.join(root, rel);
    let parsed: ReturnType<typeof matter>;
    try {
      parsed = matter(fs.readFileSync(abs, 'utf8'));
    } catch (e) {
      errors.push(`${rel}: invalid frontmatter (${(e as Error).message.split('\n')[0]})`);
      parsed = matter('');
    }
    const { data, content } = parsed;
    const dir = path.posix.dirname(rel) === '.' ? '' : path.posix.dirname(rel);
    const base = path.posix.basename(rel).replace(/\.mdx?$/, '');
    const shortId = String(data.id ?? base);
    const h1 = firstH1(content);
    return {
      id: dir ? `${dir}/${shortId}` : shortId,
      shortId,
      abs,
      rel,
      dir,
      route: routeOf(rel, data),
      frontmatter: data,
      body: content,
      h1,
      label: String(data.sidebar_label ?? data.title ?? h1 ?? base),
      position: typeof data.sidebar_position === 'number' ? data.sidebar_position : undefined
    };
  });

  const byRoute = new Map<string, DocEntry>();
  const byFile = new Map<string, DocEntry>();
  const byId = new Map<string, DocEntry>();
  for (const e of entries) {
    if (byRoute.has(e.route)) errors.push(`Duplicate route ${e.route}: ${e.rel} and ${byRoute.get(e.route)!.rel}`);
    if (byId.has(e.id)) errors.push(`Duplicate doc id ${e.id}`);
    byRoute.set(e.route, e);
    byFile.set(e.abs, e);
    byId.set(e.id, e);
  }

  /** Resolve a doc id the way Docusaurus does: full id, then id relative to a folder, then short id */
  const findDoc = (id: string, dir = ''): DocEntry | undefined =>
    byId.get(id) ??
    (dir ? byId.get(`${dir}/${id}`) : undefined) ??
    entries.find((e) => e.shortId === id && (!dir || e.dir === dir || e.dir.startsWith(`${dir}/`)));

  /* ---------------------------------------------------------------------- */
  /* Sidebars                                                               */
  /* ---------------------------------------------------------------------- */

  const cardItems = new Map<string, SidebarItem[]>();

  function autogenerated(dir: string): SidebarItem[] {
    type Sortable = { position?: number; name: string; item: SidebarItem };
    const children: Sortable[] = [];
    const subdirs = new Set<string>();

    for (const e of entries) {
      if (e.dir === dir) {
        children.push({
          position: e.position,
          name: path.posix.basename(e.rel),
          item: { type: 'doc', label: e.label, route: e.route }
        });
      } else if (e.dir.startsWith(dir ? `${dir}/` : '')) {
        const sub = e.dir.slice(dir ? dir.length + 1 : 0).split('/')[0];
        subdirs.add(path.posix.join(dir, sub));
      }
    }

    for (const sub of subdirs) {
      const config = readCategory(root, sub);
      let items = autogenerated(sub);
      let route: string | undefined;
      if (config.link?.type === 'doc') {
        const doc = findDoc(config.link.id, sub);
        if (!doc) errors.push(`_category_.json in ${sub}: unknown doc id ${config.link.id}`);
        else {
          route = doc.route;
          // The index page is the category link itself; don't repeat it as a child
          items = items.filter((i) => !(i.type === 'doc' && i.route === route));
          cardItems.set(route, items);
        }
      }
      children.push({
        position: config.position,
        name: path.posix.basename(sub),
        item: {
          type: 'category',
          label: config.label ?? path.posix.basename(sub),
          route,
          collapsed: config.collapsed ?? true,
          items
        }
      });
    }

    children.sort((a, b) => {
      if (a.position !== undefined && b.position !== undefined && a.position !== b.position)
        return a.position - b.position;
      if (a.position !== undefined && b.position === undefined) return -1;
      if (a.position === undefined && b.position !== undefined) return 1;
      return a.name.localeCompare(b.name);
    });
    return children.map((c) => c.item);
  }

  function resolveItems(items: SidebarConfigItem[]): SidebarItem[] {
    return items.flatMap((item): SidebarItem[] => {
      if (item.type === 'autogenerated') return autogenerated(item.dirName);
      if (item.type === 'link') return [{ type: 'link', label: item.label, href: item.href }];
      const doc = findDoc(item.id);
      if (!doc) {
        errors.push(`sidebars.ts: unknown doc id ${item.id}`);
        return [];
      }
      return [{ type: 'doc', label: item.label ?? doc.label, route: doc.route }];
    });
  }

  /** Version of a monorepo package. release-please updates it when a release is merged. */
  function packageVersion(name: string): string | undefined {
    const file = path.resolve(projectRoot, '..', name, 'pyproject.toml');
    const version = fs.existsSync(file) && fs.readFileSync(file, 'utf8').match(/^version\s*=\s*"([^"]+)"/m)?.[1];
    if (version) return version;
    errors.push(`sidebars.ts: no version found for package ${name}`);
    return undefined;
  }

  const config = await loadSidebars(root);
  const sections: Section[] = Object.entries(config).map(([id, sidebar]) => {
    const items = resolveItems(sidebar.items);
    const first = flatten(items)[0];
    const version = sidebar.package && packageVersion(sidebar.package);
    return {
      id,
      label: sidebar.label,
      route: first?.route ?? DOCS_BASE,
      ...(version ? { version } : {}),
      items
    };
  });

  // Sibling lists for ::doc-cards on pages that aren't category links
  for (const section of sections) {
    const walk = (items: SidebarItem[]) => {
      for (const item of items) {
        if (item.type === 'doc' && !cardItems.has(item.route)) cardItems.set(item.route, items);
        if (item.type === 'category') walk(item.items);
      }
    };
    walk(section.items);
  }

  /* ---------------------------------------------------------------------- */
  /* Per-doc metadata: section, breadcrumbs, prev/next                      */
  /* ---------------------------------------------------------------------- */

  const meta = new Map<string, DocMeta>();
  for (const section of sections) {
    const flat = flatten(section.items);
    const trail = (items: SidebarItem[], route: string, crumbs: Crumb[]): Crumb[] | undefined => {
      for (const item of items) {
        if (item.type === 'doc' && item.route === route) return crumbs;
        if (item.type === 'category') {
          const crumb = { label: item.label, route: item.route };
          if (item.route === route) return crumbs;
          const found = trail(item.items, route, [...crumbs, crumb]);
          if (found) return found;
        }
      }
      return undefined;
    };

    flat.forEach(({ route, label }, i) => {
      const doc = byRoute.get(route);
      if (!doc || meta.has(route)) return;
      const fm = doc.frontmatter;
      const sectionCrumb: Crumb = { label: section.label, route: section.route };
      const crumbs = trail(section.items, route, [])!;
      const pick = (key: 'pagination_next' | 'pagination_prev', fallback?: { label: string; route: string }) => {
        if (fm[key] === null) return undefined;
        if (typeof fm[key] === 'string') {
          const target = findDoc(fm[key]);
          return target ? { label: target.label, route: target.route } : undefined;
        }
        return fallback;
      };
      meta.set(route, {
        route,
        file: path.relative(projectRoot, doc.abs),
        heading: doc.h1 ?? String(fm.title ?? label),
        title: String(fm.title ?? doc.h1 ?? label),
        description: typeof fm.description === 'string' ? fm.description : '',
        section: section.id,
        breadcrumbs: route === section.route ? [] : [sectionCrumb, ...crumbs.filter((c) => c.route !== section.route)],
        prev: pick('pagination_prev', flat[i - 1]),
        next: pick('pagination_next', flat[i + 1]),
        editUrl: fm.custom_edit_url === null ? undefined : `${EDIT_BASE}${path.relative(projectRoot, doc.abs)}`
      });
    });
  }

  for (const e of entries) {
    if (!meta.has(e.route)) errors.push(`${e.rel} is not part of any sidebar`);
  }

  return { root, entries, byRoute, byFile, sections, meta, cardItems, errors };
}

/** Docs in sidebar order (category index pages included) */
export function flatten(items: SidebarItem[]): { route: string; label: string }[] {
  return items.flatMap((item) => {
    if (item.type === 'doc') return [{ route: item.route, label: item.label }];
    if (item.type === 'category')
      return [...(item.route ? [{ route: item.route, label: item.label }] : []), ...flatten(item.items)];
    return [];
  });
}
