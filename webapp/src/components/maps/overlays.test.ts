import { describe, expect, it } from 'vitest';
import {
  cloudPixels,
  findOverlay,
  overlayTime,
  overlaysQuery,
  parseOverlays,
  parseFrames,
  parseStrikes,
  parseTimeRange,
  scheduledRange,
  strikesUrl,
  wmsTime
} from './overlays';

const at = (iso: string): number => Date.parse(iso);

describe('parseTimeRange', () => {
  it('reads an interval', () => {
    const xml =
      '<Layer><Dimension name="time" default="2026-12-07T06:00:00Z" units="ISO8601" nearestValue="1">' +
      '2021-06-06T15:00:00.000Z/2026-12-07T06:00:00.000Z/PT3H</Dimension></Layer>';
    expect(parseTimeRange(xml)).toEqual({ start: at('2021-06-06T15:00:00Z'), end: at('2026-12-07T06:00:00Z') });
  });

  it('reads a list of times', () => {
    const xml = '<Dimension name="time">2026-12-07T00:00:00Z,2026-12-07T01:00:00Z,2026-12-07T02:00:00Z</Dimension>';
    expect(parseTimeRange(xml)).toEqual({ start: at('2026-12-07T00:00:00Z'), end: at('2026-12-07T02:00:00Z') });
  });

  it('returns null without a time dimension', () => {
    expect(parseTimeRange('<Layer><Name>x</Name></Layer>')).toBeNull();
    expect(parseTimeRange('<Dimension name="time">garbage</Dimension>')).toBeNull();
  });
});

describe('parseFrames', () => {
  it('reads the past radar frames', () => {
    const json = JSON.stringify({
      host: 'https://api.librewxr.net',
      radar: {
        past: [
          { time: 1796718000, path: '/v2/radar/1796718000' },
          { time: 1796724600, path: '/v2/radar/1796724600' }
        ],
        nowcast: [{ time: 1796725200, path: '/v2/radar/1796725200' }]
      }
    });
    expect(parseFrames(json)).toEqual({ start: 1796718000 * 1000, end: 1796724600 * 1000 });
  });

  it('returns null without frames', () => {
    expect(parseFrames('{"radar":{"past":[]}}')).toBeNull();
    expect(parseFrames('<html>')).toBeNull();
  });
});

describe('radar', () => {
  it('has tiles of each frame', () => {
    const { source } = findOverlay('radar');
    expect(source.kind === 'tiles' && source.url(1796724600 * 1000)).toBe(
      'https://api.librewxr.net/v2/radar/1796724600/256/{z}/{x}/{y}/2/1_1.png'
    );
  });

  it('shows the frame closest to a time, within the last 2 hours', () => {
    const radar = findOverlay('radar');
    const range = { start: at('2026-12-08T08:00:00Z'), end: at('2026-12-08T09:50:00Z') };
    expect(overlayTime(radar, range, at('2026-12-08T10:04:00Z'))).toBe(at('2026-12-08T09:50:00Z'));
    expect(overlayTime(radar, range, at('2026-12-08T09:00:00Z'))).toBe(at('2026-12-08T09:00:00Z'));
    expect(overlayTime(radar, range, at('2026-12-08T06:00:00Z'))).toBeNull();
  });
});

describe('overlayTime', () => {
  const clouds = findOverlay('clouds');
  const range = { start: at('2021-06-06T15:00:00Z'), end: at('2026-12-07T06:00:00Z') };

  it('picks the closest image', () => {
    expect(overlayTime(clouds, range, at('2025-01-01T13:00:00Z'))).toBe(at('2025-01-01T12:00:00Z'));
    expect(overlayTime(clouds, range, at('2025-01-01T13:40:00Z'))).toBe(at('2025-01-01T15:00:00Z'));
  });

  it('shows the latest image for later times, within the maximum age', () => {
    expect(overlayTime(clouds, range, at('2026-12-07T09:00:00Z'))).toBe(range.end);
    expect(overlayTime(clouds, range, at('2026-12-07T12:00:00Z'))).toBe(range.end);
    expect(overlayTime(clouds, range, at('2026-12-07T12:01:00Z'))).toBeNull();
  });

  it('has no image before the first one', () => {
    expect(overlayTime(clouds, range, at('2020-01-01T00:00:00Z'))).toBeNull();
  });
});

describe('overlays in the URL', () => {
  it('parses known overlays', () => {
    expect(parseOverlays({ layers: 'radar,clouds,foo' })).toEqual(['clouds', 'radar']);
    expect(parseOverlays({ layers: ['clouds'] })).toEqual(['clouds']);
    expect(parseOverlays({ layers: 'foo' })).toEqual([]);
    expect(parseOverlays({})).toEqual([]);
  });

  it('writes them', () => {
    expect(overlaysQuery(['lightning', 'clouds'])).toBe('clouds,lightning');
    expect(overlaysQuery(['clouds'])).toBe('clouds');
    expect(overlaysQuery([])).toBeUndefined();
  });
});

describe('wmsTime', () => {
  it('formats a time without milliseconds', () => {
    expect(wmsTime(at('2026-12-07T06:00:00Z'))).toBe('2026-12-07T06:00:00Z');
  });
});

describe('cloudPixels', () => {
  it('makes warm ground transparent and cold clouds opaque', () => {
    const data = new Uint8ClampedArray([
      // Ground
      40, 40, 40, 255,
      // Thin cloud
      130, 130, 130, 255,
      // Cold cloud top
      250, 250, 250, 255,
      // No data
      200, 200, 200, 0
    ]);
    cloudPixels(data);
    expect(data[3]).toBe(0);
    expect(data[7]).toBeGreaterThan(0);
    expect(data[11]).toBeGreaterThan(data[7]);
    expect(data[15]).toBe(0);
    // Denser clouds are darker
    expect(data[8]).toBeLessThan(data[4]);
  });
});

describe('scheduledRange', () => {
  const MINUTE = 60 * 1000;

  it('ends at the latest step that is at least the delay old', () => {
    const range = scheduledRange(5 * MINUTE, 6 * MINUTE, 60 * MINUTE, at('2026-12-08T09:14:13Z'));
    expect(range).toEqual({ start: at('2026-12-08T08:05:00Z'), end: at('2026-12-08T09:05:00Z') });
    expect(scheduledRange(5 * MINUTE, 6 * MINUTE, 0, at('2026-12-08T09:16:00Z')).end).toBe(at('2026-12-08T09:10:00Z'));
  });

  it('shows the lightning strikes of the last 2 hours', () => {
    const lightning = findOverlay('lightning');
    const range = scheduledRange(lightning.step, 0, 2 * 60 * MINUTE, at('2026-12-08T09:14:13Z'));
    // Live: up to the current minute
    expect(overlayTime(lightning, range, at('2026-12-08T09:14:13Z'))).toBe(at('2026-12-08T09:14:00Z'));
    expect(overlayTime(lightning, range, at('2026-12-08T08:00:00Z'))).toBe(at('2026-12-08T08:00:00Z'));
    expect(overlayTime(lightning, range, at('2026-12-08T06:00:00Z'))).toBeNull();
  });
});

describe('strikes', () => {
  it('requests the area and the minutes back to the start of the window', () => {
    const url = strikesUrl(
      'https://api.librewxr.net/v2/lightning',
      [5, 47.123, 15, 55],
      at('2026-12-08T09:00:00Z'),
      at('2026-12-08T09:44:10Z')
    );
    expect(url).toBe('https://api.librewxr.net/v2/lightning?bbox=5.00,47.12,15.00,55.00&minutes=45');
    // At most the 2 hours LibreWXR keeps
    expect(strikesUrl('x', [0, 0, 1, 1], at('2026-12-08T00:00:00Z'), at('2026-12-08T09:00:00Z'))).toBe(
      'x?bbox=0.00,0.00,1.00,1.00&minutes=120'
    );
  });

  it('reads the strikes of the window', () => {
    const strike = (utc: string, lon: number, lat: number) => ({
      type: 'Feature',
      properties: { utc, energy: 1e-13, satellite: 'meteosat12' },
      geometry: { type: 'Point', coordinates: [lon, lat] }
    });
    const json = {
      type: 'FeatureCollection',
      features: [
        strike('2026-12-08T09:29:59+00:00', 10, 50),
        strike('2026-12-08T09:30:00+00:00', 11, 51),
        strike('2026-12-08T09:00:00+00:00', 12, 52),
        strike('2026-12-08T09:31:00+00:00', 13, 53),
        { type: 'Feature', properties: {}, geometry: null }
      ]
    };
    expect(parseStrikes(json, at('2026-12-08T09:00:00Z'), at('2026-12-08T09:30:00Z'))).toEqual([
      { lat: 50, lon: 10, time: at('2026-12-08T09:29:59Z') },
      { lat: 51, lon: 11, time: at('2026-12-08T09:30:00Z') }
    ]);
    expect(parseStrikes(null, 0, 1)).toEqual([]);
  });
});
