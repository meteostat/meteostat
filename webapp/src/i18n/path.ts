/**
 * Locale-aware paths.
 *
 * The router base is `/`. App routes live under `/:locale`, the docs are English-only and
 * unprefixed. App links rendered inside the docs point to the visitor's preferred locale.
 */
import { ref } from 'vue';
import { SUPPORTED_LOCALES, DEFAULT_LOCALE } from './locales';

const STORAGE_KEY = 'locale';

/** English-only area that lives outside the locale prefix */
export const isEnglishOnlyPath = (path: string) => /^\/docs(\/|$)/.test(path);

let loaded = DEFAULT_LOCALE;
/** Reactive, so links re-render once the visitor's locale is known (after hydration) */
const preferred = ref(DEFAULT_LOCALE);
let pending: string | undefined;

function storage(): Storage | undefined {
  try {
    return typeof window !== 'undefined' ? window.localStorage : undefined;
  } catch {
    return undefined; // Storage unavailable (private mode)
  }
}

/** Called once per page load (and per pre-rendered page at build time) */
export function initLocales(loadedLocale: string, path: string): void {
  loaded = loadedLocale;
  if (!isEnglishOnlyPath(path)) {
    preferred.value = loadedLocale;
    pending = undefined;
    try {
      storage()?.setItem(STORAGE_KEY, loadedLocale);
    } catch {
      // ignore
    }
    return;
  }
  // Docs markup is pre-rendered with English app links; the visitor's locale is applied
  // after hydration (activatePreferredLocale) so the first client render matches the HTML.
  preferred.value = DEFAULT_LOCALE;
  const stored = storage()?.getItem(STORAGE_KEY) ?? null;
  const browser = typeof navigator !== 'undefined' ? navigator.language?.slice(0, 2) : undefined;
  pending = [stored, browser].find((l): l is string => !!l && SUPPORTED_LOCALES.includes(l)) ?? DEFAULT_LOCALE;
}

/** Switch app links to the visitor's locale (call after mounting) */
export function activatePreferredLocale(): void {
  if (pending) preferred.value = pending;
  pending = undefined;
}

/** Locale of the loaded i18n messages */
export const loadedLocale = () => loaded;

/** Locale used for app links */
export const preferredLocale = () => preferred.value;

/** `/station/10637` → `/de/station/10637`, `/` → `/de/` */
export function localePath(path = '/'): string {
  const clean = path.startsWith('/') ? path : `/${path}`;
  return clean === '/' ? `/${preferred.value}/` : `/${preferred.value}${clean}`;
}
