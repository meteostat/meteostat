/** URL of a country flag (ISO 3166-1 alpha-2), served from public/assets/flags (flag-icons, MIT) */
export const flagUrl = (country?: string | null): string =>
  `/assets/flags/4x3/${/^[a-z]{2}$/i.test(country ?? '') ? country!.toLowerCase() : 'xx'}.svg`;
