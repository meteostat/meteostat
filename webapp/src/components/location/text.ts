import type { Period, Rank } from '~/utils/climate';
import type { Format } from './format';

type Translate = (key: string, values?: Record<string, unknown>) => string;

export const periodLabel = ([start, end]: Period): string => `${start}–${end}`;

/** "Warmest since 1935" or "Rank 14 of 90 (warmest first), since 1935", from the closer end */
export function rankText(t: Translate, rank: Rank | null, kind: 'temp' | 'prcp'): string | null {
  if (!rank) return null;
  const top = rank.fromTop <= rank.fromBottom;
  const direction = kind === 'temp' ? (top ? 'warm' : 'cold') : top ? 'wet' : 'dry';
  const position = top ? rank.fromTop : rank.fromBottom;
  return position === 1
    ? t(`rank.record.${direction}`, { since: rank.since })
    : t(`rank.${direction}`, { rank: position, count: rank.count, since: rank.since });
}

/** Below this difference, a month counts as normal */
const NEAR_NORMAL = 0.3;

/** "1.4 °C warmer than normal" */
export function anomalyText(t: Translate, format: Format, anomaly: number): string {
  if (Math.abs(anomaly) < NEAR_NORMAL) return t('anomaly.near');
  return t(anomaly > 0 ? 'anomaly.warmer' : 'anomaly.colder', { value: format.temp(Math.abs(anomaly)) });
}

/** Description of a climate class (Köppen–Geiger), e.g. Cfb → "Temperate, no dry season, warm summer" */
export function climateText(t: Translate, code: string): string {
  const [group, second, third] = code;
  const parts = [t(`koppen.group.${group}`)];
  if (group === 'A' || group === 'E') parts.push(t(`koppen.${code}`));
  else if (group === 'B') parts.push(t(`koppen.B${second}`), t(`koppen.${third}`));
  else parts.push(t(`koppen.${second}`), t(`koppen.${third}`));
  const text = parts.join(', ');
  return text;
}
