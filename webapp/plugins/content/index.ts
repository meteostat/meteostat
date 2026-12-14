/**
 * Meteostat content plugin: the docs compiled at build time.
 *
 *   virtual:content/docs   DocsManifest
 *   /docs/**.md            PageModule (one lazy chunk per page)
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import type { Plugin } from 'vite';
import matter from 'gray-matter';
import { AssetRegistry, ASSET_PREFIX } from './assets.ts';
import { loadDocs, DOCS_BASE, type DocsCollection } from './collections/docs.ts';
import { renderMarkdown, type RenderResult, type RenderContext } from './markdown.ts';
import { docCardsHtml, changelogHtml, fallbackRenderer, excerptOf, type ChangelogEntry } from './html.ts';
import { buildSearchIndex } from './search.ts';
import { emitAll } from './emit.ts';
import type { DocsManifest, DocMeta, PageModule } from './types.ts';

export interface ContentOptions {
  /** Project root (defaults to Vite root) */
  root?: string;
}

export interface Content {
  docs: DocsCollection;
  assets: AssetRegistry;
  docsRendered: Map<string, RenderResult>;
  changelogs: Map<string, { dir: string; entries: ChangelogEntry[] }>;
  docsManifest: DocsManifest;
  searchIndex: string;
  errors: string[];
  warnings: string[];
}

const VIRTUAL_DOCS = 'virtual:content/docs';
const RESOLVED_DOCS = '\0virtual:content/docs';
const LOCALE_PATH = /^\/(en|de|it|es|nl|fr|pt|ru)(\/|$)/;

export async function buildContent(projectRoot: string): Promise<Content> {
  const errors: string[] = [];
  const warnings: string[] = [];
  const assets = new AssetRegistry();
  const docs = await loadDocs(path.join(projectRoot, 'docs'), projectRoot);
  errors.push(...docs.errors);

  /* ---------------------------------------------------------------------- */
  /* Link resolution                                                        */
  /* ---------------------------------------------------------------------- */

  const anchorChecks: { from: string; route: string; hash: string; url: string }[] = [];

  /** Resolve an authored link to its final URL: relative .md paths, docs-root paths or slugs */
  function resolveLink(url: string, fromAbs: string, fromRoute: string, fail: (m: string) => void): string {
    if (/^[a-z][a-z0-9+.-]*:/i.test(url) || url.startsWith('//')) return url;
    const [, pathPart = '', query = '', hash = ''] = url.match(/^([^?#]*)(\?[^#]*)?(#.*)?$/) ?? [];
    if (!pathPart) {
      if (hash) anchorChecks.push({ from: fromAbs, route: fromRoute, hash: hash.slice(1), url });
      return url;
    }
    if (pathPart === '/' || LOCALE_PATH.test(pathPart)) return url; // app routes

    let target: string | undefined;
    if (!pathPart.startsWith('/')) {
      target = docs.byFile.get(path.resolve(path.dirname(fromAbs), decodeURIComponent(pathPart)))?.route;
    } else {
      const docsPath =
        pathPart === DOCS_BASE || pathPart.startsWith(`${DOCS_BASE}/`) ? pathPart.slice(DOCS_BASE.length) : pathPart;
      const clean = docsPath.replace(/\/+$/, '');
      if (/\.mdx?$/.test(clean)) target = docs.byFile.get(path.join(docs.root, clean))?.route;
      else if (clean === '' || docs.byRoute.has(`${DOCS_BASE}${clean}`)) target = `${DOCS_BASE}${clean}`;
    }
    if (!target) {
      fail(`Broken link "${url}"`);
      return url;
    }
    if (hash) anchorChecks.push({ from: fromAbs, route: target, hash: hash.slice(1), url });
    return target + query + hash;
  }

  /* ---------------------------------------------------------------------- */
  /* Changelogs (rendered before the pages that embed them)                 */
  /* ---------------------------------------------------------------------- */

  const changelogs = new Map<string, { dir: string; entries: ChangelogEntry[] }>();
  for (const doc of docs.entries) {
    for (const m of doc.body.matchAll(/::changelog\{id="([\w-]+)"\}/g)) {
      const dir = path.join(path.dirname(doc.abs), '_changelog');
      const entries: ChangelogEntry[] = [];
      if (fs.existsSync(dir)) {
        for (const file of fs.readdirSync(dir).sort()) {
          const fm = file.match(/^(\d{4}-\d{2}-\d{2})-(.+)\.md$/);
          if (!fm) continue;
          const abs = path.join(dir, file);
          const rel = path.relative(projectRoot, abs);
          const { data, content } = matter(fs.readFileSync(abs, 'utf8'));
          if (!data.title) errors.push(`${rel}: changelog entry without title`);
          const date = data.date instanceof Date ? data.date.toISOString().slice(0, 10) : String(data.date ?? fm[1]);
          const rendered = await renderMarkdown(content, {
            file: abs,
            assets,
            resolveLink: (url) => resolveLink(url, abs, doc.route, (msg) => errors.push(`${rel}: ${msg}`)),
            error: (msg) => errors.push(`${rel}: ${msg}`),
            fallback: fallbackRenderer(projectRoot)
          });
          entries.push({
            anchor: `changelog-${date}-${fm[2]}`,
            title: String(data.title ?? fm[2]),
            date,
            html: rendered.html
          });
        }
      }
      entries.sort((a, b) => b.date.localeCompare(a.date));
      changelogs.set(m[1], { dir, entries });
    }
  }

  /* ---------------------------------------------------------------------- */
  /* Rendering                                                              */
  /* ---------------------------------------------------------------------- */

  const excerpts = new Map<string, string>();
  for (const d of docs.entries) excerpts.set(d.route, String(d.frontmatter.description ?? excerptOf(d.body)));

  const fallback = fallbackRenderer(projectRoot);
  const context = (abs: string, route: string, fm: Record<string, any>): RenderContext => {
    const rel = path.relative(projectRoot, abs);
    const fail = (msg: string) => errors.push(`${rel}: ${msg}`);
    return {
      file: abs,
      assets,
      resolveLink: (url) => resolveLink(url, abs, route, fail),
      error: fail,
      tocMin: fm.toc_min_heading_level,
      tocMax: fm.toc_max_heading_level,
      docCards: (file, skipCurrent) => docCardsHtml(docs, excerpts, file, skipCurrent),
      changelog: (id) => {
        const log = changelogs.get(id);
        if (!log) {
          fail(`unknown changelog "${id}"`);
          return '';
        }
        return changelogHtml(id, log.entries);
      },
      fallback
    };
  };

  const docsRendered = new Map<string, RenderResult>();
  await Promise.all(
    docs.entries.map(async (d) => {
      docsRendered.set(d.route, await renderMarkdown(d.body, context(d.abs, d.route, d.frontmatter)));
    })
  );

  // Anchor validation (warnings, like Docusaurus' onBrokenAnchors)
  const changelogIds = new Set([...changelogs.values()].flatMap((c) => c.entries.map((e) => e.anchor)));
  for (const check of anchorChecks) {
    const ids = docsRendered.get(check.route)?.ids;
    if (ids && !ids.has(check.hash) && !changelogIds.has(check.hash)) {
      warnings.push(`${path.relative(projectRoot, check.from)}: unknown anchor "${check.url}"`);
    }
  }

  /* ---------------------------------------------------------------------- */
  /* Manifest + search                                                      */
  /* ---------------------------------------------------------------------- */

  const docsMeta: Record<string, DocMeta> = {};
  for (const [route, meta] of docs.meta) {
    const rendered = docsRendered.get(route);
    const doc = docs.byRoute.get(route)!;
    docsMeta[route] = {
      ...meta,
      heading: rendered?.h1 ?? meta.heading,
      title: String(doc.frontmatter.title ?? rendered?.h1 ?? meta.title),
      description: meta.description || (rendered?.firstParagraph ?? '').slice(0, 300)
    };
  }

  const searchIndex = buildSearchIndex(docs, docsMeta, docsRendered);
  const searchHash = crypto.createHash('sha256').update(searchIndex).digest('hex').slice(0, 8);

  return {
    docs,
    assets,
    docsRendered,
    changelogs,
    docsManifest: {
      sections: docs.sections,
      docs: docsMeta,
      searchIndexUrl: `${ASSET_PREFIX}search-${searchHash}.json`
    },
    searchIndex,
    errors,
    warnings
  };
}

/* -------------------------------------------------------------------------- */
/* Vite plugin                                                                */
/* -------------------------------------------------------------------------- */

export default function contentPlugin(options: ContentOptions = {}): Plugin {
  let root = options.root ?? process.cwd();
  let isBuild = false;
  let isSsrBuild = false;
  let content: Promise<Content> | undefined;

  const report = (c: Content, logger: { warn: (m: string) => void; error: (m: string) => void }) => {
    for (const w of c.warnings) logger.warn(`[content] ${w}`);
    for (const e of c.errors) logger.error(`[content] ${e}`);
  };

  const load = () => {
    content = buildContent(root);
    return content;
  };

  const pageOf = async (id: string): Promise<PageModule | undefined> => {
    const c = await content!;
    const doc = c.docs.byFile.get(path.resolve(id.split('?')[0]));
    if (!doc) return undefined;
    const r = c.docsRendered.get(doc.route)!;
    return { segments: r.segments, toc: r.toc };
  };

  const isContentFile = (file: string) => file.startsWith(path.join(root, 'docs') + path.sep);

  return {
    name: 'meteostat:content',
    enforce: 'pre',

    configResolved(config) {
      root = options.root ?? config.root;
      isBuild = config.command === 'build';
      isSsrBuild = !!config.build.ssr;
    },

    async buildStart() {
      const started = Date.now();
      const c = await load();
      report(c, { warn: (m) => this.warn(m), error: (m) => this.warn(m) });
      if (isBuild && c.errors.length) this.error(`${c.errors.length} content error(s), see above`);
      this.info?.(`[content] ${c.docs.entries.length} docs in ${Date.now() - started} ms`);
    },

    resolveId(id) {
      return id === VIRTUAL_DOCS ? RESOLVED_DOCS : undefined;
    },

    async load(id) {
      if (id === RESOLVED_DOCS) return `export default ${JSON.stringify((await content!).docsManifest)}`;
      if (/\.mdx?(\?.*)?$/.test(id) && isContentFile(path.resolve(id.split('?')[0]))) {
        const page = await pageOf(id);
        return `export default ${JSON.stringify(page ?? { segments: [], toc: [] })}`;
      }
      return undefined;
    },

    configureServer(s) {
      // Content assets + search index
      s.middlewares.use(async (req, res, next) => {
        const url = (req.url ?? '').split('?')[0];
        if (!url.startsWith(ASSET_PREFIX)) return next();
        const c = await content!;
        if (url === c.docsManifest.searchIndexUrl) {
          res.setHeader('content-type', 'application/json');
          return res.end(c.searchIndex);
        }
        const file = c.assets.files.get(url);
        if (!file) return next();
        const types: Record<string, string> = {
          '.png': 'image/png',
          '.jpg': 'image/jpeg',
          '.jpeg': 'image/jpeg',
          '.gif': 'image/gif',
          '.svg': 'image/svg+xml',
          '.webp': 'image/webp'
        };
        res.setHeader('content-type', types[path.extname(file).toLowerCase()] ?? 'application/octet-stream');
        fs.createReadStream(file).pipe(res);
      });
      // Files the build emits (raw Markdown, llms.txt, sitemap, feeds, data JSON), from memory
      const emitted = new WeakMap<Content, Map<string, string | Uint8Array>>();
      const fileTypes: Record<string, string> = {
        '.md': 'text/markdown; charset=utf-8',
        '.txt': 'text/plain; charset=utf-8',
        '.xml': 'application/xml; charset=utf-8',
        '.json': 'application/json; charset=utf-8'
      };
      s.middlewares.use(async (req, res, next) => {
        // Module requests (e.g. /docs/overview.md?import for the page's own source file) share
        // paths with the emitted files, so leave them to Vite
        if ((req.url ?? '').includes('?') || req.headers['sec-fetch-dest'] === 'script') return next();
        const url = decodeURI(req.url ?? '');
        const type = fileTypes[path.extname(url)];
        if (!type || !(url.startsWith('/docs/') || url === '/docs.md' || url === '/llms.txt')) return next();
        const c = await content!;
        let files = emitted.get(c);
        if (!files) {
          files = new Map();
          emitAll(c, root, (fileName, source) => files!.set(`/${fileName}`, source));
          emitted.set(c, files);
        }
        const file = files.get(url);
        if (file === undefined) return next();
        res.setHeader('content-type', type);
        res.end(file);
      });
      // SPA fallback for doc routes with dots (/docs/python/api/meteostat.Point)
      s.middlewares.use((req, _res, next) => {
        const url = (req.url ?? '').split('?')[0];
        if (
          /^\/docs(\/|$)/.test(url) &&
          !/\.(md|json|xml|txt)$/.test(url) &&
          req.headers.accept?.includes('text/html')
        ) {
          req.url = '/index.html';
        }
        next();
      });
    },

    async handleHotUpdate(ctx) {
      if (!isContentFile(ctx.file)) return undefined;
      const c = await load();
      report(c, ctx.server.config.logger);
      const manifest = ctx.server.moduleGraph.getModuleById(RESOLVED_DOCS);
      if (manifest) ctx.server.moduleGraph.invalidateModule(manifest);
      for (const mod of ctx.server.moduleGraph.idToModuleMap.values()) {
        if (mod.file && isContentFile(mod.file)) ctx.server.moduleGraph.invalidateModule(mod);
      }
      ctx.server.ws.send({ type: 'full-reload' });
      return [];
    },

    async generateBundle() {
      // The SSR bundle only renders pages (scripts/ssg.ts); files are emitted by the client build
      if (isSsrBuild) return;
      const c = await content!;
      emitAll(c, root, (fileName, source) => this.emitFile({ type: 'asset', fileName, source }));
    }
  };
}
