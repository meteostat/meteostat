import { describe, expect, it } from 'vitest';
import { clusterRadius, findParameter, formatValue, MAP_DENSITIES, DEFAULT_DENSITY } from './parameters';

describe('clusterRadius', () => {
  it('maps density levels to cluster radii, from fewer to more stations', () => {
    expect(clusterRadius(0)).toBe(MAP_DENSITIES[0]);
    expect(clusterRadius(MAP_DENSITIES.length - 1)).toBe(MAP_DENSITIES[MAP_DENSITIES.length - 1]);
    expect(MAP_DENSITIES[0]).toBeGreaterThan(MAP_DENSITIES[MAP_DENSITIES.length - 1]);
  });

  it('falls back to the default for invalid settings', () => {
    for (const level of [undefined, null, -1, 99, 1.5, '2']) {
      expect(clusterRadius(level)).toBe(MAP_DENSITIES[DEFAULT_DENSITY]);
    }
  });
});

describe('detailDigits', () => {
  it('shows temperature and wind with one decimal in the station details, whole numbers on the map', () => {
    for (const id of ['temp', 'tmin', 'tmax', 'txmn', 'txmx', 'wspd', 'wpgt']) {
      const parameter = findParameter(id)!;
      expect(formatValue(parameter, 12.34, 'metric', 'en')).toBe('12');
      expect(formatValue(parameter, 12.34, 'metric', 'en', parameter.detailDigits?.metric)).toBe('12.3');
    }
    const temp = findParameter('temp')!;
    expect(formatValue(temp, 20, 'imperial', 'en', temp.detailDigits?.imperial)).toBe('68.0');
  });
});
