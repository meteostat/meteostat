export const SUPPORTED_LANGUAGES = [
  {
    locale: 'en',
    name: 'English',
    default: true
  },
  {
    locale: 'de',
    name: 'Deutsch'
  },
  {
    locale: 'it',
    name: 'Italiano'
  },
  {
    locale: 'es',
    name: 'Español'
  },
  {
    locale: 'nl',
    name: 'Nederlands'
  },
  {
    locale: 'fr',
    name: 'Français'
  },
  {
    locale: 'pt',
    name: 'Português'
  },
  {
    locale: 'ru',
    name: 'Русский'
  }
];

export const SUPPORTED_LOCALES = SUPPORTED_LANGUAGES.map((l) => l.locale);

export const DEFAULT_LANGUAGE = SUPPORTED_LANGUAGES.find((l) => l.default);

export const DEFAULT_LOCALE = DEFAULT_LANGUAGE?.locale as string;

export function extractLocaleFromPath(path = '', userLang: null | string = null): string {
  const [_, maybeLocale] = path.split('/');
  if (typeof navigator !== 'undefined') {
    // The first supported one of the browser's languages, like in the worker
    const languages = navigator.languages?.length ? navigator.languages : [navigator.language ?? ''];
    userLang = languages.map((l) => l.slice(0, 2).toLowerCase()).find((l) => SUPPORTED_LOCALES.includes(l)) ?? null;
  }
  userLang = typeof userLang === 'string' && SUPPORTED_LOCALES.includes(userLang) ? userLang : null;
  return SUPPORTED_LOCALES.includes(maybeLocale) ? maybeLocale : userLang || DEFAULT_LOCALE;
}
