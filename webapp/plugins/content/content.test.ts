/**
 * Content integrity: the real docs build without errors, every
 * former URL still resolves, and the Markdown pipeline handles the Docusaurus-era syntax.
 */
import fs from 'node:fs';
import path from 'node:path';
import { beforeAll, describe, expect, it } from 'vitest';
import { buildContent, type Content } from './index.ts';
import { renderMarkdown, type RenderContext } from './markdown.ts';
import { formatValue, parseChart, tableRows } from './chart.ts';
import { AssetRegistry } from './assets.ts';
import {
  devSiteRedirect,
  blogRedirect,
  docsRedirect,
  COOKBOOK_REDIRECTS,
  DOCS_REDIRECTS,
  BLOG_REDIRECTS,
  APP_PAGES
} from '../../src/seo/redirects.ts';

const ROOT = path.resolve(import.meta.dirname, '../..');
const fixture = (name: string) => fs.readFileSync(path.join(import.meta.dirname, '__fixtures__', name), 'utf8');

let content: Content;
beforeAll(async () => {
  content = await buildContent(ROOT);
});

/** Does a site path resolve to a docs page (and #anchor), an emitted file or an app page? */
function resolves(target: string): boolean {
  const [p, hash] = target.split('#');
  if (hash) return !!content.docsRendered.get(p)?.ids.has(hash);
  if (p === '/' || p === '/docs' || content.docsManifest.docs[p]) return true;
  // App pages that replaced docs pages (the worker adds the locale)
  if (Object.values(APP_PAGES).includes(p)) return true;
  // Files emitted at build time
  return /^\/docs\/(parameters|providers|context7)\.json$|^\/docs\/llms\.txt$|^\/docs\/changelog\/\w+\/(rss|atom)\.xml$/.test(
    p
  );
}

describe('content build', () => {
  it('has no errors or warnings', () => {
    expect(content.errors).toEqual([]);
    expect(content.warnings).toEqual([]);
  });

  it('builds all docs', () => {
    expect(content.docs.entries.length).toBeGreaterThan(90);
  });

  it('has a Cookbook section with at least two recipes', () => {
    const recipes = Object.values(content.docsManifest.docs).filter((d) => d.section === 'cookbookSidebar');
    expect(recipes.map((d) => d.route)).toEqual(
      expect.arrayContaining([
        '/docs/cookbook',
        '/docs/cookbook/germany-temperature-heatmap',
        '/docs/cookbook/dwd-climate-data'
      ])
    );
  });
});

describe('legacy URLs', () => {
  it('every Docusaurus URL maps to a page in one hop', () => {
    const urls = fixture('docusaurus-urls.txt').trim().split('\n');
    expect(urls).toHaveLength(119);
    const broken = urls.filter((url) => !resolves(devSiteRedirect(url)));
    expect(broken).toEqual([]);
  });

  it('every former blog post has an explicit redirect to an existing page', () => {
    const slugs = fixture('former-blog-posts.txt').trim().split('\n');
    expect(slugs.filter((slug) => !BLOG_REDIRECTS[slug])).toEqual([]);
    expect(slugs.filter((slug) => !resolves(blogRedirect(`/${slug}`)))).toEqual([]);
  });

  it('sends blog index, tags, feeds and unknown posts to the docs', () => {
    expect(blogRedirect('')).toBe('/docs');
    expect(blogRedirect('/tag/cookbook')).toBe('/docs/cookbook');
    expect(blogRedirect('/tag/python')).toBe('/docs');
    expect(blogRedirect('/rss.xml')).toBe('/docs');
    expect(blogRedirect('/no-such-post/')).toBe('/docs');
    expect(blogRedirect('/germany-temperature-heatmap/')).toBe('/docs/cookbook/germany-temperature-heatmap');
  });

  it('removed docs pages redirect to existing pages', () => {
    for (const target of Object.values(DOCS_REDIRECTS)) expect(resolves(`/docs${target}`), target).toBe(true);
    for (const removed of Object.keys(DOCS_REDIRECTS)) expect(resolves(`/docs${removed}`), removed).toBe(false);
    expect(docsRedirect('/docs/python/api/meteostat.stations.nearby')).toBe('/docs/python/api/meteostat.nearby');
    expect(docsRedirect('/docs/python/api/meteostat.stations')).toBeUndefined();
    expect(devSiteRedirect('/python/api/meteostat.stations.meta.html')).toBe(
      '/docs/python/api/meteostat.station-function'
    );
  });

  it('cookbook redirects point at existing pages', () => {
    for (const target of Object.values(COOKBOOK_REDIRECTS)) expect(resolves(target), target).toBe(true);
  });

  it('maps dev.meteostat.net paths', () => {
    expect(devSiteRedirect('/')).toBe('/docs');
    expect(devSiteRedirect('/formats.html')).toBe('/docs/formats');
    expect(devSiteRedirect('/python/api/meteostat.Point')).toBe('/docs/python/api/meteostat.Point');
    expect(devSiteRedirect('/python/')).toBe('/docs/python');
    expect(devSiteRedirect('/bulk/hourly.html')).toBe('/docs/data/bulk/hourly');
    expect(devSiteRedirect('/python/api/stations/region.html')).toBe('/docs/python/api/meteostat.stations');
    expect(devSiteRedirect('/tags/datasets')).toBe('/docs/cookbook');
    expect(devSiteRedirect('/cookbook/python/location-input')).toBe('/docs/python/timeseries#location-input');
    expect(devSiteRedirect('/changelog/bulk/rss.xml')).toBe('/docs/changelog/bulk/rss.xml');
    expect(devSiteRedirect('/overview')).toBe('/docs');
    expect(devSiteRedirect('/donate.html')).toBe('/sponsor');
    expect(devSiteRedirect('/cookbook/python')).toBe('/docs/cookbook');
    expect(devSiteRedirect('/guide/')).toBe('/docs');
  });

  it('maps VuePress-era paths to existing docs', () => {
    const legacy = [
      '/guide',
      '/sources',
      '/bulk',
      '/bulk/daily',
      '/bulk/stations',
      '/python/hourly',
      '/python/point',
      '/python/api/daily',
      '/python/api/timeseries/fetch'
    ];
    expect(legacy.filter((p) => !resolves(devSiteRedirect(p)))).toEqual([]);
  });
});

describe('docs model (Docusaurus parity)', () => {
  it('derives slugs from frontmatter and paths', () => {
    expect(content.docs.byRoute.get('/docs/python')?.rel).toBe('python/overview.md');
    expect(content.docs.byRoute.get('/docs/python/api/meteostat.TimeSeries.fetch')?.rel).toBe(
      'python/api/meteostat.TimeSeries.fetch.md'
    );
    expect(content.docs.byRoute.get('/docs')?.rel).toBe('overview.md');
  });

  it('orders sections like the docs bar', () => {
    expect(content.docsManifest.sections.map((s) => s.label)).toEqual([
      'Meteostat',
      'Python',
      'CLI',
      'Datasets',
      'API',
      'MCP',
      'Cookbook'
    ]);
  });

  it('shows the latest version of Meteostat Python, the CLI and the API (MCP server)', () => {
    const versions = Object.fromEntries(content.docsManifest.sections.map((s) => [s.label, s.version]));
    for (const [label, pkg] of [
      ['Python', 'python'],
      ['CLI', 'cli'],
      ['MCP', 'api']
    ]) {
      const pyproject = fs.readFileSync(path.join(ROOT, '..', pkg, 'pyproject.toml'), 'utf8');
      expect(versions[label]).toMatch(/^\d+\.\d+\.\d+/);
      expect(pyproject).toContain(`version = "${versions[label]}"`);
    }
    expect(versions.Datasets).toBeUndefined();
  });

  it('builds breadcrumbs and pagination', () => {
    const hourly = content.docsManifest.docs['/docs/python/timeseries/hourly'];
    expect(hourly.breadcrumbs.map((c) => c.label)).toEqual(['Python', 'Time Series']);
    expect(hourly.prev?.route).toBe('/docs/python/timeseries');
    expect(hourly.next?.route).toBe('/docs/python/timeseries/daily');
  });
});

describe('markdown pipeline', () => {
  const ctx = (overrides: Partial<RenderContext> = {}): RenderContext => ({
    file: path.join(ROOT, 'docs/test.md'),
    assets: new AssetRegistry(),
    resolveLink: (url) => url,
    error: (message) => {
      throw new Error(message);
    },
    fallback: (widget) => `<div data-fallback="${widget}"></div>`,
    ...overrides
  });
  const html = async (md: string, c = ctx()) =>
    (await renderMarkdown(md, c)).segments.map((s) => ('html' in s ? s.html : `[${s.widget}]`)).join('');

  it('rejects scriptable raw HTML but keeps harmless HTML', async () => {
    const errors: string[] = [];
    const c = ctx({ error: (message) => errors.push(message) });
    const out = await html(
      '<details><summary>More</summary>Text<br/></details>\n\n' +
        '<img src="x.png" onerror="alert(1)">\n\n<a href="javascript:alert(1)">x</a>\n\n<script>alert(1)</script>\n',
      c
    );
    expect(out).toContain('<details>');
    expect(out).not.toMatch(/onerror|javascript:|<script/i);
    expect(errors).toHaveLength(3);
  });

  it('lifts the H1 and supports explicit heading ids', async () => {
    const result = await renderMarkdown('# Title\n\n## 🔌 Access {#access}\n\n## Plain heading\n', ctx());
    expect(result.h1).toBe('Title');
    expect(result.toc).toEqual([
      { id: 'access', text: 'Access', level: 2 },
      { id: 'plain-heading', text: 'Plain heading', level: 2 }
    ]);
  });

  it('renders admonitions with titles', async () => {
    const out = await html(':::warning\nCareful.\n:::\n\n:::tip[Performance Tip]\nFast.\n:::');
    expect(out).toContain('admonition admonition-warning');
    expect(out).toContain('>Warning<');
    expect(out).toContain('>Performance Tip<');
  });

  it('turns tabs into a widget with one segment list per tab', async () => {
    const md =
      '::::::tabs\n:::::tab{label="A" value="a" default}\nFirst\n:::::\n:::::tab{label="B" value="b"}\nSecond\n:::::\n::::::';
    const { segments } = await renderMarkdown(md, ctx());
    const tabs = segments.find((s) => 'widget' in s);
    expect(tabs && 'widget' in tabs && tabs.props.tabs).toEqual([
      { label: 'A', value: 'a', default: true },
      { label: 'B', value: 'b', default: false }
    ]);
    expect(tabs && 'children' in tabs && tabs.children?.length).toBe(2);
  });

  it('turns chart blocks into chart widgets and rejects invalid ones', async () => {
    const spec = {
      type: 'bar',
      title: 'Errors',
      unit: '%',
      signed: true,
      categories: ['`temp`', '`prcp`'],
      series: [{ name: 'Change', values: [-1.25, 0] }]
    };
    const { segments } = await renderMarkdown('```chart\n' + JSON.stringify(spec) + '\n```', ctx());
    const chart = segments.find((s) => 'widget' in s);
    expect(chart && 'widget' in chart && chart.widget).toBe('chart');
    expect(chart && 'props' in chart && chart.props.spec.title).toBe('Errors');

    const errors: string[] = [];
    await renderMarkdown(
      '```chart\n{"type": "pie", "title": "x", "categories": ["a"]}\n```',
      ctx({ error: (m) => errors.push(m) })
    );
    await renderMarkdown('```chart\nnot json\n```', ctx({ error: (m) => errors.push(m) }));
    expect(errors).toHaveLength(2);
    expect(errors[0]).toContain('unknown type');
  });

  it('formats chart values and builds the table view', () => {
    const spec = parseChart(
      JSON.stringify({
        type: 'heatmap',
        title: 'Options',
        unit: '%',
        signed: true,
        categories: ['Daily `temp`'],
        columns: ['1', '2'],
        columnGroups: [{ name: '`power`', span: 2 }],
        values: [[-0.04, 2.25]],
        notes: [[null, 'n=5']]
      })
    );
    expect(formatValue(spec, 1.25)).toBe('+1.3%');
    expect(formatValue(spec, -0.04)).toBe('0.0%');
    expect(formatValue(spec, -2)).toBe('−2.0%');
    expect(formatValue(spec, null)).toBe('–');
    expect(tableRows(spec)).toEqual({
      header: ['', '`power`: 1', '`power`: 2'],
      rows: [['Daily `temp`', '0.0%', '+2.3% (n=5)']]
    });
    expect(() => parseChart(JSON.stringify({ ...spec, columnGroups: [{ name: 'x', span: 1 }] }))).toThrow(
      'columnGroups'
    );
  });

  it('highlights lines marked with Docusaurus magic comments', async () => {
    const out = await html('```python\na = 1\n# highlight-next-line\nb = 2\n```');
    expect(out).not.toContain('highlight-next-line');
    expect(out.match(/class="line highlighted"/g)).toHaveLength(1);
    expect(out).toContain('code-copy');
  });

  it('keeps accidental text directives as text', async () => {
    expect(await html('Ratio is 1:2 and Note:this stays.')).toContain('Note:this stays');
  });

  it('reports broken links', async () => {
    const errors: string[] = [];
    await renderMarkdown(
      '[x](/nowhere)',
      ctx({ resolveLink: (u) => (errors.push(`Broken link "${u}"`), u), error: (m) => errors.push(m) })
    );
    expect(errors).toEqual(['Broken link "/nowhere"']);
  });

  it('marks external links', async () => {
    const out = await html('[GitHub](https://github.com/meteostat) and [home](https://meteostat.net/en/)');
    expect(out).toContain('class="external"');
    expect(out.match(/target="_blank"/g)).toHaveLength(1);
  });
});
