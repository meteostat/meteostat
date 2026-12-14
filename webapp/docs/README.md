# Meteostat Docs

The developer documentation served at [meteostat.net/docs](https://meteostat.net/docs). Pages are plain
Markdown (CommonMark + GitHub Flavored Markdown) plus a few directives. They are compiled at build time by
`plugins/content`.

```bash
npm run dev      # http://localhost:3333/docs (hot reload on save)
npm test         # content integrity: links, tags, legacy URLs
npm run build    # fails on broken links or unknown directives
```

## Pages

One Markdown file per page. The URL follows the file path: `python/timeseries/hourly.md` is served at
`/docs/python/timeseries/hourly`. The rules match Docusaurus, so no URLs changed during the move.

```yaml
---
title: Hourly Data | Time Series | Datasets   # <title>; falls back to the H1
sidebar_label: Hourly Data                     # label in the sidebar
sidebar_position: 2                            # order within the folder
slug: /data/timeseries                         # optional: absolute or relative URL
id: data-timeseries-overview                   # optional: id referenced by _category_.json / sidebars.ts
description: Short summary for search engines  # optional: defaults to the first paragraph
pagination_next: null                          # optional: hide or override prev/next
toc_max_heading_level: 4                       # optional: TOC depth (default h2–h3)
custom_edit_url: null                          # optional: hide "Edit this page"
---
```

The first `# H1` is the page heading. Folders get their label, position and index page from `_category_.json`.
The sections (tabs in the docs bar) and their order are defined in `sidebars.ts`.

## Syntax

| What | Markdown |
| --- | --- |
| Admonition | `:::tip` … `:::` (also `info`, `note`, `important`, `warning`, `caution`, `danger`). Custom title: `:::tip[Performance Tip]` |
| Tabs | `::::::tabs`, then one `:::::tab{label="Hourly" value="hourly" default}` … `:::::` per tab, then `::::::` |
| Cards for the current section | `::doc-cards` |
| Interface cards (Python, CLI, Datasets, API, …; landing page) | `::interface-cards` |
| Changelog (entries in `./_changelog/YYYY-MM-DD-slug.md`) | `::changelog{id="bulk"}` (also publishes RSS/Atom feeds) |
| Parameters / providers tables | `::parameters-table`, `::providers-table` (data in `src/data/*.json`) |
| Heading anchor | `## 🔌 Access {#access}` |
| Highlight lines | `# highlight-next-line`, or `# highlight-start` … `# highlight-end` inside a code block |
| File name on a code block | ` ```python title="example.py" ` |
| Diagram | ` ```mermaid ` (`click` links may point to docs paths) |
| Images | `![Alt text](./image.png)`, next to the Markdown file |

Links can point at Markdown files (`./meteostat.Point.md`) or at docs paths (`/python/timeseries`). Every internal
link is checked at build time.

## Cookbook

`cookbook/` holds complete, runnable recipes (the **Cookbook** section). A good recipe solves one real task end to
end, shows the result first, explains each step, and ends with the complete script. Put images next to the
Markdown file.

## Data

The parameters and providers tables read `src/data/parameters.json` and `src/data/providers.json`. See
[`src/data/README.md`](../src/data/README.md) for how they're generated.

`context7.json` is the [Context7](https://context7.com) ownership claim. It's published at `/docs/context7.json`, the
URL Context7 checks, so don't move or rename it.
