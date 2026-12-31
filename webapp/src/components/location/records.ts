import { lastCompleteMonth, monthValues, yearValues } from '~/utils/climate';
import type { Parameter, Row } from '~/utils/meteostat';
import type { Format } from './format';
import type { Kpi } from './KpiRow.vue';

type Translate = (key: string, values?: Record<string, unknown>) => string;

/** Records need at least this much data */
const MIN_MONTHS = 120;
const MIN_YEARS = 10;

/** Records of the whole monthly and annual data of a location, without the current month */
export function recordKpis(t: Translate, format: Format, monthly: Row[], annual: Row[]): Kpi[] {
  const months = monthly.filter((row) => row.time <= lastCompleteMonth());
  const month = (key: string, parameter: Parameter, text: (v: number) => string, lowest = false): Kpi[] => {
    const values = monthValues(months, parameter);
    if (values.length < MIN_MONTHS) return [];
    const best = values.reduce((a, b) => ((lowest ? b.value < a.value : b.value > a.value) ? b : a));
    return [{ label: t(`record.${key}`), value: text(best.value), note: format.month(best.time) }];
  };
  const year = (key: string, parameter: Parameter, text: (v: number) => string): Kpi[] => {
    const values = yearValues(annual, parameter).filter((v) => v.value !== null);
    if (values.length < MIN_YEARS) return [];
    const best = values.reduce((a, b) => (b.value! > a.value! ? b : a));
    return [{ label: t(`record.${key}`), value: text(best.value!), note: String(best.year) }];
  };
  return [
    ...month('hottest', 'txmx', format.temp),
    ...month('coldest', 'txmn', format.temp, true),
    ...month('warmestMonth', 'temp', format.temp),
    ...month('coldestMonth', 'temp', format.temp, true),
    ...month('wettestMonth', 'prcp', format.prcp),
    ...month('sunniestMonth', 'tsun', format.hours),
    ...year('warmestYear', 'temp', format.temp),
    ...year('wettestYear', 'prcp', format.prcp)
  ];
}
