import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import { useSettingsStore } from '~/stores/settings';

/** Numbers, differences and dates in the visitor's language and units (values are in these units already) */
export function useFormat() {
  // Only the language: the messages belong to the component, which calls useI18n itself
  const { locale } = useI18n({ useScope: 'global' });
  const settings = useSettingsStore();

  const formatters = new Map<string, Intl.NumberFormat>();
  const number = (value: number, digits = 1): string => {
    const key = `${locale.value}-${digits}`;
    if (!formatters.has(key)) {
      formatters.set(
        key,
        new Intl.NumberFormat(locale.value, { minimumFractionDigits: digits, maximumFractionDigits: digits })
      );
    }
    const text = formatters.get(key)!.format(value);
    // No "-0.0", and a proper minus sign
    return /[1-9]/.test(text) ? text.replace('-', '−') : text.replace(/[-−]/, '');
  };
  /** With sign: +1.2, −0.4, 0.0 */
  const signed = (value: number, digits = 1): string => {
    const text = number(value, digits);
    return value > 0 && /[1-9]/.test(text) ? `+${text}` : text;
  };

  const units = computed(() => ({ ...settings.units, pres: 'hPa', tsun: 'h' }));
  /** Totals of a month or year; inches need more decimals */
  const prcpDigits = (value: number) => {
    const amount = Math.abs(value);
    if (settings.imperial) return amount < 10 ? 2 : amount < 100 ? 1 : 0;
    return amount < 10 ? 1 : 0;
  };

  const temp = (value: number, digits = 1) => `${number(value, digits)} ${units.value.temp}`;
  const tempDiff = (value: number, digits = 1) => `${signed(value, digits)} ${units.value.temp}`;
  const prcp = (value: number, digits = prcpDigits(value)) => `${number(value, digits)} ${units.value.prcp}`;
  const prcpDiff = (value: number) => `${signed(value, prcpDigits(value))} ${units.value.prcp}`;
  const percent = (value: number) => `${number(value, 0)} %`;
  const height = (meters: number) =>
    settings.imperial ? `${number(meters * 3.28084, 0)} ft` : `${number(meters, 0)} m`;
  const distance = (km: number) => {
    const value = settings.imperial ? km * 0.621371 : km;
    return `${number(value, value < 10 ? 1 : 0)} ${settings.imperial ? 'mi' : 'km'}`;
  };
  /** Sunshine duration: the API returns minutes */
  const hours = (minutes: number) => `${number(minutes / 60, 0)} h`;

  const date = (options: Intl.DateTimeFormatOptions) =>
    new Intl.DateTimeFormat(locale.value, { ...options, timeZone: 'UTC' });
  /** Months of the year in the nominative, e.g. for chart labels */
  const monthNames = (month: 'short' | 'long' | 'narrow'): string[] =>
    Array.from({ length: 12 }, (_, i) => date({ month }).format(new Date(Date.UTC(2023, i, 1))));
  /** YYYY-MM → "November 2026" */
  const month = (time: string, style: 'short' | 'long' = 'long'): string => {
    const text = date({ month: style, year: 'numeric' }).format(new Date(`${time}-01T00:00:00Z`));
    return text.charAt(0).toLocaleUpperCase(locale.value) + text.slice(1);
  };
  /** YYYY-MM-DD → "Nov 5, 2026" */
  const day = (time: string): string =>
    date({ dateStyle: 'medium' }).format(new Date(`${time.slice(0, 10)}T00:00:00Z`));

  return {
    locale,
    settings,
    units,
    number,
    signed,
    temp,
    tempDiff,
    prcp,
    prcpDiff,
    percent,
    height,
    distance,
    hours,
    monthNames,
    month,
    day
  };
}

export type Format = ReturnType<typeof useFormat>;
