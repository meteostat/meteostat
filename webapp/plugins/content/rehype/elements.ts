/**
 * Small element tweaks: responsive tables, external links, lazy images.
 */
import type { Root, Element } from 'hast';
import { visit, SKIP } from 'unist-util-visit';

export default function rehypeElements() {
  return (tree: Root) => {
    visit(tree, 'element', (node: Element, index, parent) => {
      if (node.tagName === 'table' && parent && index !== undefined && !(parent as Element).properties?.dataTable) {
        node.properties = {
          ...node.properties,
          className: [...((node.properties?.className as string[]) ?? []), 'table']
        };
        parent.children[index] = {
          type: 'element',
          tagName: 'div',
          properties: { className: ['table-wrapper'], dataTable: '' },
          children: [node]
        };
        return SKIP;
      }

      if (node.tagName === 'a') {
        const href = String(node.properties?.href ?? '');
        if (/^https?:\/\//.test(href) && !/^https?:\/\/(www\.)?meteostat\.net(\/|$)/.test(href)) {
          node.properties = {
            ...node.properties,
            target: '_blank',
            rel: ['noopener', 'noreferrer'],
            className: [...((node.properties?.className as string[]) ?? []), 'external']
          };
        }
      }

      if (node.tagName === 'img') {
        node.properties = { loading: 'lazy', decoding: 'async', ...node.properties };
      }
      return undefined;
    });
  };
}
