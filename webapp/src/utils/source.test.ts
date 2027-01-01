import { describe, expect, it } from 'vitest';
import { sourceUrl, isStationId } from './source';

const API = 'https://d.meteostat.net';
const POINT = { lat: 52.52, lon: 13.405, alt: 34 };

describe('sourceUrl', () => {
  it('uses the station endpoint if a station is given', () => {
    expect(sourceUrl(API, 'hourly', '10382', POINT)).toBe(`${API}/app/proxy/stations/hourly?station=10382`);
    expect(sourceUrl(API, 'normals', 'ETNB0', POINT)).toBe(`${API}/app/proxy/stations/normals?station=ETNB0`);
  });

  it('uses the point endpoint with the elevation if no station is given', () => {
    expect(sourceUrl(API, 'daily', null, POINT)).toBe(`${API}/app/proxy/point/daily?lat=52.52&lon=13.405&alt=34`);
  });

  it('leaves out a missing elevation and rounds a fractional one', () => {
    expect(sourceUrl(API, 'hourly', null, { lat: 1, lon: 2, alt: null })).toBe(
      `${API}/app/proxy/point/hourly?lat=1&lon=2`
    );
    expect(sourceUrl(API, 'hourly', null, { lat: 1, lon: 2 })).toBe(`${API}/app/proxy/point/hourly?lat=1&lon=2`);
    expect(sourceUrl(API, 'hourly', null, { lat: 1, lon: 2, alt: 12.6 })).toBe(
      `${API}/app/proxy/point/hourly?lat=1&lon=2&alt=13`
    );
  });
});

describe('isStationId', () => {
  it('accepts five-character IDs only', () => {
    expect(isStationId('10382')).toBe(true);
    expect(isStationId('ETNB0')).toBe(true);
    expect(isStationId('1038')).toBe(false);
    expect(isStationId(['10382'])).toBe(false);
    expect(isStationId(undefined)).toBe(false);
  });
});
