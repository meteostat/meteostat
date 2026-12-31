const names = new Map<string, Intl.DisplayNames>();

/** Name of a country (ISO 3166-1 alpha-2) in a language, or the code if it has none */
export function countryName(code: string, locale: string): string {
  try {
    if (!names.has(locale)) names.set(locale, new Intl.DisplayNames([locale], { type: 'region', fallback: 'code' }));
    return names.get(locale)!.of(code) ?? code;
  } catch {
    // Not a country code
    return code;
  }
}
