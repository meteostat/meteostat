/**
 * Links, images and code meta:
 *
 *  - internal links are resolved at build time to /docs/… (unknown targets fail the build)
 *  - images become hashed assets with width/height
 *  - ```mermaid blocks become widgets (click links resolved too)
 *  - ```chart blocks (JSON, see ChartSpec) become chart widgets
 *  - code meta strings survive rehype-raw (stored as a property)
 */
import path from 'node:path';
import type { Root } from 'mdast';
import { visit } from 'unist-util-visit';
import type { RenderContext } from '../markdown.ts';
import { parseChart } from '../chart.ts';

export default function remarkLinks(ctx: RenderContext) {
  return (tree: Root) => {
    visit(tree, (node) => {
      if (node.type === 'link' || node.type === 'definition') {
        node.url = ctx.resolveLink(node.url);
      }

      if (node.type === 'image') {
        if (/^(https?:)?\/\//.test(node.url)) return;
        const abs = path.resolve(path.dirname(ctx.file), decodeURIComponent(node.url));
        try {
          const image = ctx.assets.register(abs);
          node.url = image.src;
          node.data = {
            ...node.data,
            hProperties: {
              width: image.width,
              height: image.height,
              loading: 'lazy',
              decoding: 'async'
            }
          };
        } catch (e) {
          ctx.error((e as Error).message);
        }
      }

      if (node.type === 'code') {
        if (node.lang === 'chart') {
          let spec;
          try {
            spec = parseChart(node.value);
          } catch (e) {
            ctx.error((e as Error).message);
            return;
          }
          Object.assign(node, {
            type: 'paragraph',
            data: { hName: 'x-widget', hProperties: { dataWidget: 'chart', dataProps: JSON.stringify({ spec }) } },
            children: []
          });
          return;
        }
        if (node.lang === 'mermaid') {
          const code = node.value.replace(
            /(click\s+\S+\s+")([^"]+)(")/g,
            (_, a: string, url: string, b: string) => a + ctx.resolveLink(url) + b
          );
          const replacement = {
            type: 'paragraph',
            data: {
              hName: 'x-widget',
              hProperties: { dataWidget: 'mermaid', dataProps: JSON.stringify({ code }) }
            },
            children: []
          };
          Object.assign(node, replacement);
          return;
        }
        if (node.meta) {
          node.data = { ...node.data, hProperties: { ...(node.data?.hProperties ?? {}), metastring: node.meta } };
        }
      }
    });
  };
}
