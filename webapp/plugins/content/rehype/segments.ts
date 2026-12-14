/**
 * Segmenter: splits the final HAST into static HTML segments and
 * widget segments, and produces the crawler-friendly fallback HTML.
 */
import type { Root, Element, RootContent } from 'hast';
import { toHtml } from 'hast-util-to-html';
import { toString } from 'hast-util-to-string';
import type { Segment, WidgetName } from '../types.ts';

export type FallbackRenderer = (widget: WidgetName, props: Record<string, any>) => string;

// Not a type guard on purpose: a guard would narrow every other element away in the else branch
const isWidget = (node: RootContent): boolean => node.type === 'element' && node.tagName === 'x-widget';

function props(node: Element): Record<string, any> {
  try {
    return JSON.parse(String(node.properties?.dataProps ?? '{}'));
  } catch {
    return {};
  }
}

const tabsOf = (node: Element) =>
  node.children.filter((c): c is Element => c.type === 'element' && c.tagName === 'x-tab');

export function toSegments(nodes: RootContent[]): Segment[] {
  const segments: Segment[] = [];
  let buffer: RootContent[] = [];
  const flush = () => {
    const html = toHtml({ type: 'root', children: buffer }).trim();
    if (html) segments.push({ html });
    buffer = [];
  };
  for (const node of nodes) {
    if (!isWidget(node)) {
      buffer.push(node);
      continue;
    }
    flush();
    const widget = node as Element;
    const name = String(widget.properties?.dataWidget) as WidgetName;
    segments.push(
      name === 'tabs'
        ? { widget: name, props: props(widget), children: tabsOf(widget).map((tab) => toSegments(tab.children)) }
        : { widget: name, props: props(widget) }
    );
  }
  flush();
  return segments;
}

/** Static HTML for crawlers and feeds: widgets replaced by their fallback */
export function toFallbackHtml(tree: Root, render: FallbackRenderer): string {
  const replace = (nodes: RootContent[]): RootContent[] =>
    nodes.flatMap((node: RootContent): RootContent[] => {
      if (isWidget(node)) {
        const widget = node as Element;
        const name = String(widget.properties?.dataWidget) as WidgetName;
        if (name === 'tabs') {
          const labels = props(widget).tabs ?? [];
          return tabsOf(widget).flatMap((tab, i) => [
            {
              type: 'element',
              tagName: 'h4',
              properties: {},
              children: [{ type: 'text', value: labels[i]?.label ?? '' }]
            },
            ...replace(tab.children)
          ]);
        }
        return [{ type: 'raw', value: render(name, props(widget)) } as any];
      }
      if (node.type === 'element') {
        const el = node as Element;
        // Drop interactive chrome that means nothing without JS
        if (el.tagName === 'button') return [];
        return [{ ...el, children: replace(el.children) as Element['children'] }];
      }
      return [node];
    });
  return toHtml({ type: 'root', children: replace(tree.children) }, { allowDangerousHtml: true });
}

/** Plain text of a subtree (search index, excerpts) */
export const textOf = (nodes: RootContent[]) =>
  nodes
    .map((n) => toString(n as any))
    .join(' ')
    .replace(/\s+/g, ' ')
    .trim();
