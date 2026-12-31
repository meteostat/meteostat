/**
 * Weather condition codes (coco, 1–27; docs/formats.md): icons and groups for colors.
 */

/** Weather icon (src/style/weather-icons, class `wi wi-${icon}`) of a condition code */
export function conditionIcon(code: number | null | undefined): string {
  switch (code) {
    case 1:
      return 'day-sunny';
    case 2:
      return 'day-cloudy';
    case 3:
    case 4:
      return 'cloudy';
    case 5:
    case 6:
      return 'fog';
    case 7:
    case 8:
    case 9:
      return 'rain';
    case 10:
    case 11:
    case 12:
    case 13:
      return 'sleet';
    case 14:
    case 15:
    case 16:
      return 'snow';
    case 17:
    case 18:
      return 'rain-wind';
    case 19:
    case 20:
      return 'showers';
    case 21:
    case 22:
      return 'snow-wind';
    case 23:
      return 'lightning';
    case 24:
      return 'hail';
    case 25:
    case 26:
      return 'thunderstorm';
    case 27:
      return 'strong-wind';
    default:
      return 'na';
  }
}

export interface ConditionGroup {
  id: string;
  codes: number[];
  color: string;
  /** Weather icon of the group */
  icon: string;
}

/** Condition codes grouped for map colors and legends, from calm to severe */
export const CONDITION_GROUPS: ConditionGroup[] = [
  { id: 'clear', codes: [1], color: '#f2c14e', icon: 'day-sunny' },
  { id: 'fair', codes: [2], color: '#9cc3e4', icon: 'day-cloudy' },
  { id: 'cloudy', codes: [3, 4], color: '#9aa5b1', icon: 'cloudy' },
  { id: 'fog', codes: [5, 6], color: '#c8bba6', icon: 'fog' },
  { id: 'rain', codes: [7, 8, 9, 17, 18], color: '#3f83d0', icon: 'rain' },
  { id: 'sleet', codes: [10, 11, 12, 13, 19, 20], color: '#3fb3bd', icon: 'sleet' },
  { id: 'snow', codes: [14, 15, 16, 21, 22], color: '#9b86d6', icon: 'snow' },
  { id: 'thunderstorm', codes: [23, 24, 25, 26], color: '#d1495b', icon: 'thunderstorm' },
  { id: 'storm', codes: [27], color: '#7a2e8a', icon: 'strong-wind' }
];

/** Group of a condition code */
export const conditionGroup = (code: number): ConditionGroup | undefined =>
  CONDITION_GROUPS.find((group) => group.codes.includes(code));

/** Most common condition of some hours (by icon), of two the more severe one; null without any */
export function commonCondition(codes: Array<number | null>): number | null {
  const counts = new Map<string, { code: number; count: number }>();
  for (const code of codes) {
    if (code === null) continue;
    const icon = conditionIcon(code);
    if (icon === 'na') continue;
    const known = counts.get(icon);
    counts.set(icon, { code: Math.max(code, known?.code ?? 0), count: (known?.count ?? 0) + 1 });
  }
  const [first] = [...counts.values()].sort((a, b) => b.count - a.count || b.code - a.code);
  return first?.code ?? null;
}
