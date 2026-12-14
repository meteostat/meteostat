/**
 * Markdown directives:
 *
 *   :::tip[Title] … :::                      admonitions (tip, info, note, warning, danger, caution, important)
 *   ::::::tabs  :::::tab{label value default} … ::::: ::::::
 *   ::doc-cards / ::doc-cards{skip-current}
 *   ::interface-cards                        the ways to access Meteostat (docs landing page)
 *   ::changelog{id="bulk"}
 *   ::parameters-table / ::providers-table
 *
 * Static directives become raw HTML. Interactive ones become <x-widget> elements,
 * which rehype/segments.ts turns into Vue widget segments.
 */
import type { Root, Paragraph, PhrasingContent, RootContent } from 'mdast';
import type { ContainerDirective, LeafDirective, TextDirective } from 'mdast-util-directive';
import { visit, SKIP } from 'unist-util-visit';
import type { RenderContext } from '../markdown.ts';
import { interfaceCardsHtml } from '../html.ts';

const ADMONITIONS: Record<string, string> = {
  tip: 'Tip',
  info: 'Info',
  note: 'Note',
  important: 'Important',
  warning: 'Warning',
  caution: 'Caution',
  danger: 'Danger'
};

type Directive = ContainerDirective | LeafDirective | TextDirective;

function isDirective(node: any): node is Directive {
  return node.type === 'containerDirective' || node.type === 'leafDirective' || node.type === 'textDirective';
}

function widget(node: Directive, name: string, props: Record<string, unknown>) {
  node.data = {
    ...node.data,
    hName: 'x-widget',
    hProperties: { dataWidget: name, dataProps: JSON.stringify(props) }
  };
}

/** Split off the `[Label]` paragraph of a container directive */
function takeLabel(node: ContainerDirective): PhrasingContent[] | undefined {
  const first = node.children[0] as Paragraph | undefined;
  if (first?.type === 'paragraph' && first.data && (first.data as any).directiveLabel) {
    node.children.shift();
    return first.children;
  }
  return undefined;
}

export default function remarkDirectives(ctx: RenderContext) {
  return (tree: Root) => {
    visit(tree, (node, index, parent) => {
      if (!isDirective(node) || !parent || index === undefined) return undefined;
      const attrs = (node.attributes ?? {}) as Record<string, string>;

      // Text directives are almost always accidental (e.g. "Note:this"): restore the source text
      if (node.type === 'textDirective') {
        const restored: PhrasingContent[] = [{ type: 'text', value: `:${node.name}` }, ...node.children];
        parent.children.splice(index, 1, ...(restored as any));
        return [SKIP, index];
      }

      if (node.type === 'containerDirective' && node.name in ADMONITIONS) {
        const label = takeLabel(node);
        const title: Paragraph = {
          type: 'paragraph',
          data: { hName: 'p', hProperties: { className: ['admonition-title'] } },
          children: label ?? [{ type: 'text', value: ADMONITIONS[node.name] }]
        };
        const body = {
          type: 'paragraph',
          data: { hName: 'div', hProperties: { className: ['admonition-body'] } },
          children: node.children
        } as unknown as RootContent;
        node.children = [title, body as any];
        node.data = {
          ...node.data,
          hName: 'aside',
          hProperties: { className: ['admonition', `admonition-${node.name}`] }
        };
        return undefined;
      }

      // Tabs are handled by their parent ::::::tabs container
      if (node.type === 'containerDirective' && node.name === 'tab' && (parent as any).name === 'tabs')
        return undefined;

      if (node.type === 'containerDirective' && node.name === 'tabs') {
        const tabs = node.children.filter(
          (c): c is ContainerDirective => c.type === 'containerDirective' && c.name === 'tab'
        );
        const props = tabs.map((tab) => {
          const a = (tab.attributes ?? {}) as Record<string, string | null>;
          tab.data = { ...tab.data, hName: 'x-tab' };
          return {
            label: a.label ?? a.value ?? 'Tab',
            value: a.value ?? a.label ?? 'tab',
            default: a.default !== undefined
          };
        });
        node.children = tabs;
        widget(node, 'tabs', { tabs: props });
        return undefined;
      }

      if (node.type === 'leafDirective') {
        let html: string | undefined;
        switch (node.name) {
          case 'doc-cards':
            html = ctx.docCards?.(ctx.file, 'skip-current' in attrs);
            break;
          case 'interface-cards':
            html = interfaceCardsHtml();
            break;
          case 'changelog':
            html = ctx.changelog?.(attrs.id, ctx.file);
            break;
          case 'parameters-table':
          case 'providers-table':
            widget(node, node.name, {});
            return undefined;
        }
        if (html === undefined) {
          ctx.error(`Unknown or unsupported directive ::${node.name}`);
          html = '';
        }
        parent.children.splice(index, 1, { type: 'html', value: html });
        return [SKIP, index + 1];
      }

      ctx.error(`Unknown directive :::${node.name}`);
      return undefined;
    });
  };
}
