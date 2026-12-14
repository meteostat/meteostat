/**
 * One-off migration: Docusaurus MDX constructs → Markdown directives.
 *
 *   npx tsx plugins/content/scripts/migrate-from-docusaurus.ts
 *
 * Idempotent; delete after cutover.
 */
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '../../../docs');

const FENCE = /^(\s*)(```|~~~)/;

function walk(dir: string): string[] {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) return walk(p);
    return e.name.endsWith('.md') || e.name.endsWith('.mdx') ? [p] : [];
  });
}

const indentOf = (line: string) => line.match(/^\s*/)![0].length;

function dedent(lines: string[]): string[] {
  const indents = lines.filter((l) => l.trim()).map(indentOf);
  const min = indents.length ? Math.min(...indents) : 0;
  return lines.map((l) => (l.trim() ? l.slice(Math.min(min, indentOf(l))) : ''));
}

/** Dedent tab content: prose lines share one indent, each code fence body is dedented on its own */
function dedentTab(lines: string[]): string[] {
  const out: string[] = [];
  const prose: { idx: number; line: string }[] = [];
  let i = 0;
  while (i < lines.length) {
    const m = lines[i].match(FENCE);
    if (m) {
      const marker = m[2];
      const open = lines[i].trim();
      const body: string[] = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith(marker)) body.push(lines[i++]);
      i++; // closing fence
      out.push(open, ...dedent(body), marker);
    } else {
      prose.push({ idx: out.length, line: lines[i] });
      out.push(lines[i]);
      i++;
    }
  }
  const dedented = dedent(prose.map((p) => p.line));
  prose.forEach((p, k) => (out[p.idx] = dedented[k]));
  // Collapse leading/trailing blank lines
  while (out.length && !out[0].trim()) out.shift();
  while (out.length && !out[out.length - 1].trim()) out.pop();
  return out;
}

function attrs(tag: string): Record<string, string | true> {
  const result: Record<string, string | true> = {};
  for (const m of tag.matchAll(/(\w+)(?:=(?:"([^"]*)"|'([^']*)'|\{([^}]*)\}))?/g)) {
    if (m[1] === 'TabItem' || m[1] === 'Tabs') continue;
    result[m[1]] = m[2] ?? m[3] ?? m[4] ?? true;
  }
  return result;
}

function migrate(source: string): string {
  const lines = source.split('\n');
  const out: string[] = [];
  let inFence = false;
  let fenceMarker = '';

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const fence = line.match(FENCE);
    if (fence && !inFence) {
      inFence = true;
      fenceMarker = fence[2];
      out.push(line);
      continue;
    }
    if (inFence) {
      if (line.trim().startsWith(fenceMarker)) inFence = false;
      out.push(line);
      continue;
    }

    // MDX imports of Docusaurus/site components
    if (/^import\s+\w+\s+from\s+['"]@(theme|site)\//.test(line)) continue;

    // Self-closing components → leaf directives
    const replaced = line
      .replace(/<DocCardList\s+skipCurrentPage\s*\/>/, '::doc-cards{skip-current}')
      .replace(/<DocCardList\s*\/>/, '::doc-cards')
      .replace(/<Changelog\s+id=["']([\w-]+)["']\s*\/>/, '::changelog{id="$1"}')
      .replace(/<ParametersTable\s*\/>/, '::parameters-table')
      .replace(/<ProvidersTable\s*\/>/, '::providers-table')
      .replace(/className=/g, 'class=');

    // Tabs → container directives (5/4 colons, so admonitions can nest inside)
    if (/^\s*<Tabs\b[^>]*>\s*$/.test(replaced)) {
      out.push('::::::tabs');
      i++;
      while (i < lines.length && !/^\s*<\/Tabs>/.test(lines[i])) {
        const open = lines[i].match(/^\s*<TabItem\b([^>]*)>\s*$/);
        if (open) {
          const a = attrs(open[1]);
          const props = [`label="${a.label}"`, `value="${a.value}"`, a.default ? 'default' : '']
            .filter(Boolean)
            .join(' ');
          const body: string[] = [];
          i++;
          while (i < lines.length && !/^\s*<\/TabItem>/.test(lines[i])) body.push(lines[i++]);
          out.push(`:::::tab{${props}}`, '', ...dedentTab(body), '', ':::::');
        }
        i++;
      }
      out.push('::::::');
      continue;
    }

    out.push(replaced);
  }

  return out
    .join('\n')
    .replace(/\n{3,}/g, '\n\n')
    .replace(/^(---\n[\s\S]*?\n---\n)\n+/, '$1\n');
}

let changed = 0;
for (const file of walk(ROOT)) {
  const before = fs.readFileSync(file, 'utf8');
  const after = migrate(before);
  if (after !== before) {
    fs.writeFileSync(file, after);
    changed++;
    console.log('migrated', path.relative(ROOT, file));
  }
}
console.log(`${changed} files changed`);
