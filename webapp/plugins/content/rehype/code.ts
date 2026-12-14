/**
 * Code blocks:
 *  - Shiki transformer for Docusaurus magic comments (highlight-next-line, highlight-start/end)
 *  - `title="…"` meta
 *  - a wrapper with a header (language or title) and a copy button (wired up by DocContent.vue)
 */
import type { Root, Element } from 'hast';
import type { ShikiTransformer } from 'shiki';
import { visit, SKIP } from 'unist-util-visit';

const MAGIC = /^\s*(?:#|\/\/|--|<!--)\s*highlight-(next-line|start|end)\s*(?:-->)?\s*$/;

const LANGUAGE_LABELS: Record<string, string> = {
  python: 'Python',
  py: 'Python',
  bash: 'Bash',
  sh: 'Shell',
  shell: 'Shell',
  json: 'JSON',
  sql: 'SQL',
  text: 'Text',
  txt: 'Text',
  javascript: 'JavaScript',
  js: 'JavaScript',
  typescript: 'TypeScript',
  ts: 'TypeScript',
  yaml: 'YAML',
  yml: 'YAML',
  toml: 'TOML',
  html: 'HTML',
  vue: 'Vue',
  csv: 'CSV',
  ini: 'INI'
};

/** Remove magic comment lines and highlight the lines they refer to */
export function magicComments(): ShikiTransformer {
  let highlighted = new Set<number>();
  return {
    name: 'meteostat:magic-comments',
    preprocess(code) {
      highlighted = new Set();
      const out: string[] = [];
      let next = false;
      let range = false;
      for (const line of code.split('\n')) {
        const m = line.match(MAGIC);
        if (m) {
          if (m[1] === 'next-line') next = true;
          else range = m[1] === 'start';
          continue;
        }
        out.push(line);
        if (next || range) highlighted.add(out.length);
        next = false;
      }
      return out.join('\n');
    },
    line(node, line) {
      if (highlighted.has(line)) this.addClassToHast(node, 'highlighted');
    },
    pre(node) {
      const lang = this.options.lang;
      const title = (this.options.meta as Record<string, unknown> | undefined)?.title;
      node.properties.dataLang = lang;
      if (typeof title === 'string') node.properties.dataTitle = title;
      if (highlighted.size) this.addClassToHast(node, 'has-highlighted');
    }
  };
}

/** Parse `title="file.py"` style meta strings */
export function parseMetaString(meta: string): Record<string, string> {
  const result: Record<string, string> = {};
  for (const m of meta.matchAll(/(\w+)=(?:"([^"]*)"|'([^']*)'|(\S+))/g)) result[m[1]] = m[2] ?? m[3] ?? m[4];
  return result;
}

const icon = (paths: string) =>
  ({
    type: 'element',
    tagName: 'svg',
    properties: { viewBox: '0 0 16 16', width: 14, height: 14, ariaHidden: 'true', fill: 'currentColor' },
    children: [{ type: 'element', tagName: 'path', properties: { d: paths }, children: [] }]
  }) as Element;

const COPY_ICON =
  'M4 4V1.75C4 .784 4.784 0 5.75 0h8.5C15.216 0 16 .784 16 1.75v8.5A1.75 1.75 0 0 1 14.25 12H12v2.25A1.75 1.75 0 0 1 10.25 16h-8.5A1.75 1.75 0 0 1 0 14.25v-8.5C0 4.784.784 4 1.75 4Zm1.5 0h4.75C11.216 4 12 4.784 12 5.75v4.75h2.25a.25.25 0 0 0 .25-.25v-8.5a.25.25 0 0 0-.25-.25h-8.5a.25.25 0 0 0-.25.25ZM1.75 5.5a.25.25 0 0 0-.25.25v8.5c0 .138.112.25.25.25h8.5a.25.25 0 0 0 .25-.25v-8.5a.25.25 0 0 0-.25-.25Z';

/** Wrap Shiki output: <div class="code-block"><div class="code-header">…</div><pre/></div> */
export function rehypeCodeBlocks() {
  return (tree: Root) => {
    // @shikijs/rehype replaces each <pre> with a nested root node: flatten those first
    const flatten = (parent: { children: any[] }) => {
      parent.children = parent.children.flatMap((child) => (child.type === 'root' ? child.children : [child]));
      for (const child of parent.children) if ('children' in child) flatten(child);
    };
    flatten(tree);

    visit(tree, 'element', (node: Element, index, parent) => {
      if (node.tagName !== 'pre' || !parent || index === undefined) return undefined;
      const lang = String(node.properties?.dataLang ?? 'text');
      const title = node.properties?.dataTitle as string | undefined;
      const label = title ?? LANGUAGE_LABELS[lang] ?? lang.toUpperCase();
      const wrapper: Element = {
        type: 'element',
        tagName: 'div',
        properties: { className: ['code-block'], dataLang: lang },
        children: [
          {
            type: 'element',
            tagName: 'div',
            properties: { className: ['code-header'] },
            children: [
              {
                type: 'element',
                tagName: 'span',
                properties: { className: [title ? 'code-title' : 'code-lang'] },
                children: [{ type: 'text', value: label }]
              },
              {
                type: 'element',
                tagName: 'button',
                properties: { type: 'button', className: ['code-copy'], ariaLabel: 'Copy code', title: 'Copy' },
                children: [
                  icon(COPY_ICON),
                  { type: 'element', tagName: 'span', properties: {}, children: [{ type: 'text', value: 'Copy' }] }
                ]
              }
            ]
          },
          node
        ]
      };
      parent.children[index] = wrapper;
      return SKIP;
    });
  };
}
