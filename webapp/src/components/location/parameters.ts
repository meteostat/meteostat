import { useI18n } from 'vue-i18n';
import type { Granularity } from '~/utils/inventory';

const ORDER = [
  'temp',
  'tmin',
  'tmax',
  'txmn',
  'txmx',
  'dwpt',
  'rhum',
  'prcp',
  'snwd',
  'wspd',
  'wpgt',
  'wdir',
  'pres',
  'tsun',
  'cldc',
  'coco'
];
const position = (parameter: string) => (ORDER.includes(parameter) ? ORDER.indexOf(parameter) : ORDER.length);

/** Related parameters next to each other, unknown ones at the end */
export const compareParameters = (a: string, b: string): number => position(a) - position(b) || a.localeCompare(b);

/** Name of a parameter as delivered by a source; its ID if there's no translation */
export function useParameterName() {
  const { t, te } = useI18n({ useScope: 'global' });
  return (parameter: string, granularity: Granularity): string => {
    if (parameter === 'prcp') return t('$meteo.prcp');
    const key = `$params.${parameter === 'temp' && granularity !== 'hourly' ? 'tavg' : parameter}`;
    return te(key) || te(key, 'en') ? t(key) : parameter;
  };
}
