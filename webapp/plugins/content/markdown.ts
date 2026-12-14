/**
 * Markdown pipeline for the docs:
 *
 * remark-parse → gfm → directive → heading-ids → directives → links/images → remark-rehype →
 * rehype-raw → Shiki → headings/TOC → code blocks → elements → segments
 */
import { unified } from 'unified';
import remarkParse from 'remark-parse';
import remarkGfm from 'remark-gfm';
import remarkDirective from 'remark-directive';
import remarkRehype from 'remark-rehype';
import rehypeRaw from 'rehype-raw';
import rehypeSafeHtml from './rehype/safe-html.ts';
import rehypeShikiFromHighlighter from '@shikijs/rehype/core';
import { createHighlighter, type HighlighterGeneric } from 'shiki';
import type { Root, RootContent, Element } from 'hast';
import remarkHeadingIds from './remark/heading-ids.ts';
import remarkDirectives from './remark/directives.ts';
import remarkLinks from './remark/links.ts';
import rehypeHeadings, { cleanHeading, type HeadingsResult } from './rehype/headings.ts';
import { magicComments, parseMetaString, rehypeCodeBlocks } from './rehype/code.ts';
import rehypeElements from './rehype/elements.ts';
import { toSegments, toFallbackHtml, textOf, type FallbackRenderer } from './rehype/segments.ts';
import type { AssetRegistry } from './assets.ts';
import type { Segment, TocItem } from './types.ts';

export interface RenderContext {
  /** Absolute path of the Markdown file */
  file: string;
  assets: AssetRegistry;
  /** Resolve an authored URL to its final form (throws/records errors for unknown targets) */
  resolveLink: (url: string) => string;
  error: (message: string) => void;
  tocMin?: number;
  tocMax?: number;
  docCards?: (file: string, skipCurrent: boolean) => string;
  changelog?: (id: string, file: string) => string;
  fallback: FallbackRenderer;
}

export interface SearchSection {
  id?: string;
  title?: string;
  text: string;
}

export interface RenderResult {
  segments: Segment[];
  toc: TocItem[];
  h1?: string;
  /** Static HTML with widget fallbacks (pre-render, feeds) */
  html: string;
  /** Heading ids (anchor validation) */
  ids: Set<string>;
  /** Sections for the search index (intro + one per h2/h3) */
  sections: SearchSection[];
  /** First paragraph as plain text (descriptions, excerpts) */
  firstParagraph?: string;
  /** Word count (reading time) */
  words: number;
}

const LANGS = [
  'python',
  'bash',
  'shellscript',
  'json',
  'sql',
  'javascript',
  'typescript',
  'yaml',
  'toml',
  'html',
  'vue',
  'css',
  'ini',
  'csv',
  'xml',
  'diff'
];

let highlighter: Promise<HighlighterGeneric<any, any>> | undefined;
const getHighlighter = () =>
  (highlighter ??= createHighlighter({ themes: ['github-light', 'github-dark'], langs: LANGS }));

function sectionsOf(tree: Root): SearchSection[] {
  const sections: SearchSection[] = [];
  let current: { id?: string; title?: string; nodes: RootContent[] } = { nodes: [] };
  const push = () => {
    const text = textOf(current.nodes);
    if (text || current.title) sections.push({ id: current.id, title: current.title, text });
  };
  for (const node of tree.children) {
    if (node.type === 'element' && (node.tagName === 'h2' || node.tagName === 'h3')) {
      push();
      const title = cleanHeading(
        textOf(
          node.children.filter(
            (c) =>
              !(
                c.type === 'element' &&
                c.tagName === 'a' &&
                (c.properties?.className as string[] | undefined)?.includes('heading-anchor')
              )
          )
        )
      );
      current = { id: String(node.properties?.id), title, nodes: [] };
      continue;
    }
    // Code is noise in search results
    if (node.type === 'element' && (node.properties?.className as string[] | undefined)?.includes('code-block'))
      continue;
    current.nodes.push(node);
  }
  push();
  return sections;
}

export async function renderMarkdown(source: string, ctx: RenderContext): Promise<RenderResult> {
  const headings: HeadingsResult = { toc: [], ids: new Set() };
  let finalTree: Root | undefined;

  const processor = unified()
    .use(remarkParse)
    .use(remarkGfm)
    .use(remarkDirective)
    .use(remarkHeadingIds)
    .use(remarkDirectives, ctx)
    .use(remarkLinks, ctx)
    .use(remarkRehype, { allowDangerousHtml: true })
    .use(rehypeRaw)
    // Pages are rendered with v-html: no scriptable HTML from authored Markdown
    .use(rehypeSafeHtml, { error: ctx.error })
    .use(rehypeShikiFromHighlighter, await getHighlighter(), {
      themes: { light: 'github-light', dark: 'github-dark' },
      defaultColor: false,
      fallbackLanguage: 'text',
      defaultLanguage: 'text',
      addLanguageClass: true,
      parseMetaString,
      transformers: [magicComments()]
    })
    .use(rehypeHeadings, { result: headings, tocMin: ctx.tocMin ?? 2, tocMax: ctx.tocMax ?? 3 })
    .use(rehypeCodeBlocks)
    .use(rehypeElements)
    .use(() => (tree: Root) => {
      finalTree = tree;
    });

  const mdast = processor.parse(source);
  await processor.run(mdast);
  const tree = finalTree!;

  const firstP = tree.children.find((n): n is Element => n.type === 'element' && n.tagName === 'p');
  const allText = textOf(tree.children);

  return {
    segments: toSegments(tree.children),
    toc: headings.toc,
    h1: headings.h1,
    html: toFallbackHtml(tree, ctx.fallback),
    ids: headings.ids,
    sections: sectionsOf(tree),
    firstParagraph: firstP ? textOf([firstP]) : undefined,
    words: allText ? allText.split(' ').length : 0
  };
}
