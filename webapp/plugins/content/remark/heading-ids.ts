/**
 * Explicit heading IDs: `## 🔌 Access {#access}` (Docusaurus syntax).
 * Headings without one get a github-slugger ID later (rehype/headings.ts).
 */
import type { Root, Text } from 'mdast';
import { visit } from 'unist-util-visit';

const ID = /\s*\{#([\w-]+)\}\s*$/;

export default function remarkHeadingIds() {
  return (tree: Root) => {
    visit(tree, 'heading', (node) => {
      const last = node.children[node.children.length - 1];
      if (last?.type !== 'text') return;
      const match = (last as Text).value.match(ID);
      if (!match) return;
      (last as Text).value = (last as Text).value.replace(ID, '');
      node.data = { ...node.data, hProperties: { ...(node.data?.hProperties ?? {}), id: match[1] } };
    });
  };
}
