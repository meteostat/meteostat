/**
 * Guard against scriptable HTML in Markdown (raw HTML is allowed for <details>, <br>, … and the
 * pages are rendered with v-html). Runs right after rehype-raw, so it sees authored HTML before
 * Shiki and the widgets add their own markup. Anything that could execute script is removed and
 * reported as a content error, which fails the build.
 */
import type { Root, Element } from 'hast';
import { visit, SKIP } from 'unist-util-visit';

const BLOCKED_ELEMENTS = new Set([
  'script',
  'iframe',
  'frame',
  'frameset',
  'object',
  'embed',
  'applet',
  'form',
  'base',
  'meta',
  'link',
  'style',
  'noscript',
  'template'
]);

/** Properties holding URLs (hast names) */
const URL_PROPERTIES = new Set(['href', 'src', 'srcSet', 'action', 'formAction', 'xLinkHref', 'poster', 'data']);
const UNSAFE_URL = /^\s*(javascript|vbscript|data):/i;
/** Event handlers: onClick, onError, … (hast camel-cases them) */
const EVENT_HANDLER = /^on[A-Z]/;

export default function rehypeSafeHtml(options: { error: (message: string) => void }) {
  return (tree: Root) => {
    visit(tree, 'element', (node: Element, index, parent) => {
      if (BLOCKED_ELEMENTS.has(node.tagName)) {
        options.error(`<${node.tagName}> is not allowed in Markdown`);
        if (parent && index !== undefined) {
          parent.children.splice(index, 1);
          return [SKIP, index];
        }
        return SKIP;
      }
      for (const [name, value] of Object.entries(node.properties ?? {})) {
        if (EVENT_HANDLER.test(name)) {
          options.error(`event handler attribute on <${node.tagName}> is not allowed in Markdown`);
          delete node.properties[name];
        } else if (URL_PROPERTIES.has(name) && UNSAFE_URL.test(String(value))) {
          options.error(`${String(value).split(':')[0]}: URL on <${node.tagName}> is not allowed in Markdown`);
          delete node.properties[name];
        }
      }
      return undefined;
    });
  };
}
