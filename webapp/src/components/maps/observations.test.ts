import { describe, expect, it } from 'vitest';
import {
  buildObservations,
  valueAt,
  sourceAt,
  timelineSteps,
  transferables,
  MAX_AGE,
  TIMELINE_PERIOD,
  type ObservationRow,
  type StationRow
} from './observations';

const columns = ['temp', 'pres'] as const;
const t = (iso: string) => new Date(iso).getTime();
const HOUR = 60 * 60 * 1000;

const stations: StationRow[] = [
  {
    id: '10637',
    name: 'Frankfurt Airport',
    names: { de: 'Frankfurt Flughafen' },
    country: 'DE',
    latitude: 50.05,
    longitude: 8.6,
    elevation: 111
  },
  { id: '10382', name: 'Berlin Tegel', names: null, country: 'DE', latitude: 52.56, longitude: 13.31, elevation: 37 },
  { id: '99999', name: 'No coordinates', country: 'XX', latitude: null, longitude: null }
];

const rows: ObservationRow[] = [
  ['10382', new Date('2026-12-05T09:00:00Z'), 'metar', -1.5, null],
  ['10637', new Date('2026-12-05T10:00:00Z'), 'dwd_poi', 3.1, 1013.2],
  ['10637', new Date('2026-12-05T10:50:00Z'), 'metar', 3.5, null],
  ['10637', new Date('2026-12-05T11:00:00Z'), 'dwd_poi', null, 1012.8],
  ['99999', new Date('2026-12-05T11:00:00Z'), 'metar', 1, null],
  ['00000', new Date('2026-12-05T11:00:00Z'), 'metar', 1, null]
];

describe('buildObservations', () => {
  const data = buildObservations(rows, columns, stations, 'de');

  it('keeps stations with coordinates and observations, with localized names', () => {
    expect(data.stations).toEqual([
      expect.objectContaining({ index: 0, id: '10637', name: 'Frankfurt Flughafen', lat: 50.05, lon: 8.6 }),
      expect.objectContaining({ index: 1, id: '10382', name: 'Berlin Tegel', elevation: 37 })
    ]);
    expect(data.updated).toBe(t('2026-12-05T11:00:00Z'));
    expect(data.oldest).toBe(t('2026-12-05T09:00:00Z'));
  });

  it('finds the latest non-null value at or before a time', () => {
    const { temp, pres } = data.series;
    expect(valueAt(data, temp, 0, t('2026-12-05T11:00:00Z'))).toEqual([3.5, t('2026-12-05T10:50:00Z')]);
    expect(valueAt(data, temp, 0, t('2026-12-05T10:30:00Z'))).toEqual([3.1, t('2026-12-05T10:00:00Z')]);
    expect(valueAt(data, pres, 0, t('2026-12-05T11:00:00Z'))).toEqual([1012.8, t('2026-12-05T11:00:00Z')]);
    // Before the first observation
    expect(valueAt(data, temp, 0, t('2026-12-05T09:59:00Z'))).toBeUndefined();
    // No values at all
    expect(valueAt(data, pres, 1, t('2026-12-05T11:00:00Z'))).toBeUndefined();
  });

  it('drops observations older than MAX_AGE', () => {
    const observed = t('2026-12-05T09:00:00Z');
    expect(valueAt(data, data.series.temp, 1, observed + MAX_AGE)).toEqual([-1.5, observed]);
    expect(valueAt(data, data.series.temp, 1, observed + MAX_AGE + 60_000)).toBeUndefined();
  });

  it('sorts rows that are out of order', () => {
    const shuffled = buildObservations([rows[2], rows[1]], columns, stations);
    expect(valueAt(shuffled, shuffled.series.temp, 0, t('2026-12-05T10:20:00Z'))).toEqual([
      3.1,
      t('2026-12-05T10:00:00Z')
    ]);
  });

  it('ignores observations after `latest` (e.g. a wrong time in the source data)', () => {
    const future: ObservationRow = ['10382', new Date('2026-12-05T23:00:00Z'), 'metar', 5, null];
    const withFuture = buildObservations([...rows, future], columns, stations, 'en', t('2026-12-05T11:10:00Z'));
    // "Now" stays at the newest valid observation
    expect(withFuture.updated).toBe(t('2026-12-05T11:00:00Z'));
    expect(valueAt(withFuture, withFuture.series.temp, 0, t('2026-12-05T11:00:00Z'))).toEqual([
      3.5,
      t('2026-12-05T10:50:00Z')
    ]);
    expect(valueAt(withFuture, withFuture.series.temp, 1, t('2026-12-05T23:00:00Z'))).toBeUndefined();
    expect(timelineSteps(withFuture).at(-1)).toBe(t('2026-12-05T11:00:00Z'));
  });

  it('keeps the source of each value', () => {
    const { temp, pres } = data.series;
    expect(data.sources).toEqual(['dwd_poi', 'metar']);
    expect(sourceAt(data, temp, 0, t('2026-12-05T11:00:00Z'))).toBe('metar');
    expect(sourceAt(data, temp, 0, t('2026-12-05T10:30:00Z'))).toBe('dwd_poi');
    expect(sourceAt(data, pres, 0, t('2026-12-05T11:00:00Z'))).toBe('dwd_poi');
    // No value, or too old
    expect(sourceAt(data, temp, 0, t('2026-12-05T09:59:00Z'))).toBeUndefined();
    expect(sourceAt(data, temp, 1, t('2026-12-05T09:00:00Z') + MAX_AGE + 60_000)).toBeUndefined();
    expect(transferables(data)).toHaveLength(2 * 4);
  });

  it('has no sources without a source column (bulk files)', () => {
    const noSources = buildObservations(
      rows.map(([station, time, , ...values]) => [station, time, null, ...values] as ObservationRow),
      columns,
      stations
    );
    expect(noSources.sources).toEqual([]);
    expect(noSources.series.temp?.sources).toBeUndefined();
    expect(sourceAt(noSources, noSources.series.temp, 0, t('2026-12-05T11:00:00Z'))).toBeUndefined();
    expect(valueAt(noSources, noSources.series.temp, 0, t('2026-12-05T11:00:00Z'))).toEqual([
      3.5,
      t('2026-12-05T10:50:00Z')
    ]);
    expect(transferables(noSources)).toHaveLength(2 * 3);
  });

  it('handles an empty file', () => {
    const empty = buildObservations([], columns, stations);
    expect(empty).toMatchObject({ stations: [], oldest: null, updated: null });
    expect(timelineSteps(empty)).toEqual([]);
  });
});

describe('timelineSteps', () => {
  it('lists the full hours of the window, then the newest observation', () => {
    const updated = t('2026-12-05T16:44:00Z');
    // The first hours after the oldest observation (MAX_AGE) only show part of the stations
    expect(timelineSteps({ oldest: t('2026-12-05T12:10:00Z'), updated })).toEqual([
      t('2026-12-05T15:00:00Z'),
      t('2026-12-05T16:00:00Z'),
      updated
    ]);
  });

  it('covers at most TIMELINE_PERIOD', () => {
    const updated = t('2026-12-05T16:00:00Z');
    const steps = timelineSteps({ oldest: updated - 10 * 24 * HOUR, updated });
    expect(steps[0]).toBe(updated - TIMELINE_PERIOD);
    expect(steps[steps.length - 1]).toBe(updated);
    expect(steps).toHaveLength(TIMELINE_PERIOD / HOUR + 1);
  });
});
