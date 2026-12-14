import { computed, type Ref } from 'vue';
import { useHead } from '@unhead/vue';
import { SITE_URL } from '~/seo/meta';
import type { Crumb } from '@content/types.ts';

export interface ContentHead {
  title: string;
  description?: string;
  path: string;
  image?: string;
  /** Docs breadcrumbs (without the current page) for BreadcrumbList structured data */
  breadcrumbs?: Crumb[];
  /** Visible heading of the current page (last breadcrumb) */
  heading?: string;
  noindex?: boolean;
}

function structuredData(h: ContentHead): object[] {
  const data: object[] = [];
  if (h.breadcrumbs?.length) {
    const items: Crumb[] = [
      { label: 'Documentation', route: '/docs' },
      ...h.breadcrumbs,
      { label: h.heading ?? h.title, route: h.path }
    ];
    data.push({
      '@context': 'https://schema.org',
      '@type': 'BreadcrumbList',
      itemListElement: items.map((crumb, i) => ({
        '@type': 'ListItem',
        position: i + 1,
        name: crumb.label,
        ...(crumb.route ? { item: SITE_URL + crumb.route } : {})
      }))
    });
  }
  return data;
}

/**
 * <head> for docs pages: English, canonical, no hreflang,
 * Open Graph and structured data. Rendered into the static HTML at build time (SSG).
 */
export function useContentHead(head: Ref<ContentHead | null>) {
  useHead({
    title: computed(() => head.value?.title ?? 'Meteostat'),
    htmlAttrs: { lang: 'en' },
    meta: computed(() => {
      const h = head.value;
      if (!h) return [];
      const image = h.image
        ? h.image.startsWith('http')
          ? h.image
          : SITE_URL + h.image
        : `${SITE_URL}/assets/images/social-card.png`;
      return [
        { name: 'description', content: h.description ?? '' },
        { property: 'og:title', content: h.title },
        { property: 'og:description', content: h.description ?? '' },
        { property: 'og:type', content: 'website' },
        { property: 'og:url', content: SITE_URL + h.path },
        { property: 'og:image', content: image },
        { name: 'twitter:card', content: 'summary_large_image' },
        ...(h.noindex ? [{ name: 'robots', content: 'noindex' }] : [])
      ];
    }),
    link: computed<any[]>(() =>
      head.value && !head.value.noindex ? [{ rel: 'canonical', href: SITE_URL + head.value.path }] : []
    ),
    script: computed<any[]>(() =>
      head.value
        ? structuredData(head.value).map((data, i) => ({
            key: `ld-json-${i}`,
            type: 'application/ld+json',
            // JSON-LD must not be able to close the script element
            innerHTML: JSON.stringify(data).replace(/</g, '\\u003c')
          }))
        : []
    )
  });
}
