/**
 * Headings:
 *  - the first <h1> is lifted out of the content (rendered by the page header)
 *  - every h2–h6 gets an id (explicit {#id} or github-slugger, same as Docusaurus) and a hover anchor
 *  - h2/h3 (configurable) are collected into the TOC
 */
import type { Root, Element } from 'hast';
import { visit, SKIP } from 'unist-util-visit';
import { toString } from 'hast-util-to-string';
import GithubSlugger from 'github-slugger';
import type { TocItem } from '../types.ts';

export interface HeadingsResult {
  h1?: string;
  toc: TocItem[];
  ids: Set<string>;
}

const LEADING_EMOJI = /^[\p{Extended_Pictographic}\p{Emoji_Presentation}️‍\s]+/u;

/** Heading text without leading emoji (for the TOC, search and breadcrumbs) */
export const cleanHeading = (text: string) => text.replace(LEADING_EMOJI, '').trim() || text.trim();

export default function rehypeHeadings(options: { result: HeadingsResult; tocMin: number; tocMax: number }) {
  return (tree: Root) => {
    const slugger = new GithubSlugger();
    const { result } = options;

    visit(tree, 'element', (node: Element, index, parent) => {
      const level = /^h([1-6])$/.exec(node.tagName)?.[1];
      if (!level) return undefined;

      if (level === '1' && result.h1 === undefined && parent && index !== undefined) {
        result.h1 = toString(node).trim();
        parent.children.splice(index, 1);
        return [SKIP, index];
      }

      const text = toString(node).trim();
      const id = String(node.properties?.id ?? slugger.slug(text));
      if (node.properties?.id) slugger.slug(id); // reserve explicit ids so generated ones don't collide
      node.properties = { ...node.properties, id, tabIndex: -1 };
      result.ids.add(id);
      node.children.push({
        type: 'element',
        tagName: 'a',
        properties: { className: ['heading-anchor'], href: `#${id}`, ariaLabel: `Link to ${cleanHeading(text)}` },
        children: [{ type: 'text', value: '#' }]
      });

      const n = Number(level);
      if (n >= options.tocMin && n <= options.tocMax) result.toc.push({ id, text: cleanHeading(text), level: n });
      return SKIP;
    });
  };
}
