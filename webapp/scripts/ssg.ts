/**
 * Static site generation for the docs.
 *
 *   vite build                                         → dist/ (client, incl. .vite/ssr-manifest.json)
 *   vite build --ssr src/entry-server.ts --outDir dist-ssr
 *   tsx scripts/ssg.ts                                 → dist/docs.html, dist/docs/**.html
 *
 * Each page is the regular SPA shell (dist/index.html) with the server-rendered app inside #app
 * (marked data-ssg, so the client hydrates instead of re-rendering), its head tags, and preload
 * links for the CSS/JS chunks the page needs (no flash of unstyled content).
 */
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

// Production builds of Vue and vue-i18n for rendering (no dev warnings, same output as the client)
process.env.NODE_ENV = 'production';

const ROOT = path.resolve(import.meta.dirname, '..');
const DIST = path.join(ROOT, 'dist');
const SSR = path.join(ROOT, 'dist-ssr');

type Manifest = Record<string, string[]>;

interface Entry {
  routes: () => { path: string; file: string }[];
  render: (path: string) => Promise<{
    html: string;
    head: { headTags: string; bodyTagsOpen: string; bodyTags: string };
    modules: Set<string>;
    teleports: Record<string, string>;
  }>;
}

/** <link> tags for the chunks of the modules used on a page */
function preloadLinks(modules: Set<string>, manifest: Manifest): string {
  const seen = new Set<string>();
  const links: string[] = [];
  for (const id of modules) {
    for (const file of manifest[id] ?? []) {
      if (seen.has(file)) continue;
      seen.add(file);
      if (file.endsWith('.css')) links.push(`<link rel="stylesheet" href="${file}" data-ssg-css>`);
      else if (file.endsWith('.js')) links.push(`<link rel="modulepreload" crossorigin href="${file}">`);
    }
  }
  return links.join('');
}

/** Mark injected head tags so the client removes them before unhead takes over (main.ts) */
const markHeadTags = (tags: string) => tags.replace(/<(title|meta|link|script)\b/g, '<$1 data-edge');

async function main() {
  const started = Date.now();
  const template = fs.readFileSync(path.join(DIST, 'index.html'), 'utf8');
  const manifest: Manifest = JSON.parse(fs.readFileSync(path.join(DIST, '.vite/ssr-manifest.json'), 'utf8'));
  const entry: Entry = await import(pathToFileURL(path.join(SSR, 'entry-server.js')).href);

  // The SPA hides <body> until the app has mounted; pre-rendered pages are visible right away
  const shell = template
    // Each page has its own title and description
    .replace(/<(title|meta) data-edge[^>]*>([^<]*<\/title>)?\s*/g, '')
    .replace('<html class="h-100">', '<html class="h-100" lang="en">')
    .replace(/<body class="([^"]*)\bloading\b([^"]*)" style="opacity: 0;">/, '<body class="$1$2">');
  if (shell === template) throw new Error('index.html structure changed: update scripts/ssg.ts');

  let count = 0;
  for (const route of entry.routes()) {
    const { html, head, modules, teleports } = await entry.render(route.path);
    const unsupported = Object.keys(teleports).filter((target) => target !== 'body');
    if (unsupported.length) throw new Error(`${route.path}: unsupported teleport target(s) ${unsupported.join(', ')}`);
    const page = shell
      .replace('</head>', `${markHeadTags(head.headTags)}${preloadLinks(modules, manifest)}</head>`)
      .replace('<div id="app" class="h-100"></div>', `<div id="app" class="h-100" data-ssg>${html}</div>`)
      // Vue hydrates a teleport starting at target.firstChild: anchors must open the <body>
      .replace(/<body([^>]*)>\s*/, (match, attrs: string) => `<body${attrs}>${teleports.body ?? ''}`);
    const out = path.join(DIST, route.file);
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, page);
    count++;
  }

  // Build-only artefacts must not be deployed
  fs.rmSync(path.join(DIST, '.vite'), { recursive: true, force: true });
  console.log(`[ssg] ${count} pages in ${Date.now() - started} ms`);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
