/**
 * Weather overlays of the map.
 *
 * - Clouds: EUMETSAT's global "Geostationary Ring" infrared image (several geostationary satellites,
 *   every 3 hours since mid-2021), from its WMS. The image is greyscale (cold cloud tops are bright,
 *   warm ground is dark): it's turned into clouds on a transparent background in the browser (see
 *   cloudPixels). The available times come from the layer's WMS capabilities.
 * - Radar: LibreWXR's public API (librewxr.net), a radar composite of many national services
 *   (in Europe EUMETNET OPERA) with weather models filling the areas without radar, worldwide. Tiles
 *   of an image every 10 minutes, the last 2 hours (listed in its weather-maps.json). Its terms ask
 *   for considerate use: the tiles are cached by Cloudflare and the browser.
 * - Lightning: LibreWXR's strikes (GET /v2/lightning, GeoJSON points) from lightning imagers on
 *   weather satellites (GOES, Meteosat), worldwide, kept for 2 hours. The map loads the strikes of
 *   the visible area in the 30 minutes up to the selected time and draws them as dots.
 *
 * The services allow cross-origin requests.
 */

export type OverlayId = 'clouds' | 'radar' | 'lightning';

/** Images of a WMS layer */
interface WmsSource {
  kind: 'wms';
  url: string;
  layer: string;
  style: string;
}

/** Map tiles of each image time */
interface TileSource {
  kind: 'tiles';
  /** URL template ({z}, {x}, {y}) of the tiles of an image */
  url: (time: number) => string;
  /** Highest zoom level of the tiles (the map scales them up beyond) */
  maxZoom: number;
}

/** Lightning strikes (points) of the time window up to the selected time */
interface StrikesSource {
  kind: 'strikes';
  /** GeoJSON endpoint (LibreWXR's /v2/lightning) */
  url: string;
  /** Strikes this long before the selected time are shown */
  window: number;
}

export interface MapOverlay {
  id: OverlayId;
  source: WmsSource | TileSource | StrikesSource;
  /**
   * Available times: from the WMS capabilities of only this layer (GeoServer's layer endpoint),
   * from a Rain Viewer style weather-maps.json (its past frames), or computed: the latest image is
   * `delay` old at most (rounded down to a step), the first `history` before it
   */
  times: { capabilities: string } | { frames: string } | { delay: number; history: number };
  /** Time between images */
  step: number;
  /** Images this far from the selected time are shown */
  maxAge: number;
  attribution: string;
  opacity: number;
  /** Order of the overlays; Leaflet panes: tiles 200, markers 600 */
  zIndex: number;
  /** Changes the pixels of each image (RGBA) in place, e.g. cloudPixels */
  pixels?: (data: Uint8ClampedArray) => void;
}

const MINUTE = 60 * 1000;
const HOUR = 60 * MINUTE;

const LIBREWXR_API = 'https://api.librewxr.net';
/** Credit of LibreWXR and the services its composite comes from (its terms) */
const LIBREWXR_ATTRIBUTION =
  '<a href="https://librewxr.net" target="_blank" rel="noopener noreferrer">LibreWXR</a> ' +
  '(<a href="https://github.com/JoshuaKimsey/LibreWXR#data-sources" target="_blank" rel="noopener noreferrer">sources</a>)';
/** Colour scheme "Universal Blue"; smoothed, snow in its own colours */
const LIBREWXR_STYLE = '2/1_1';

/** In the order of the map options */
export const MAP_OVERLAYS: MapOverlay[] = [
  {
    id: 'clouds',
    source: {
      kind: 'wms',
      url: 'https://view.eumetsat.int/geoserver/wms',
      layer: 'mumi:worldcloudmap_ir108',
      style: ''
    },
    times: {
      capabilities:
        'https://view.eumetsat.int/geoserver/mumi/worldcloudmap_ir108/ows?service=WMS&version=1.3.0&request=GetCapabilities'
    },
    step: 3 * HOUR,
    // An image is published about 3 hours after its time: the latest one may be almost 6 hours old
    maxAge: 6 * HOUR,
    attribution: '<a href="https://view.eumetsat.int" target="_blank" rel="noopener noreferrer">&copy; EUMETSAT</a>',
    opacity: 1,
    zIndex: 300,
    pixels: cloudPixels
  },
  {
    id: 'radar',
    source: {
      kind: 'tiles',
      url: (time) => `${LIBREWXR_API}/v2/radar/${time / 1000}/256/{z}/{x}/{y}/${LIBREWXR_STYLE}.png`,
      maxZoom: 12
    },
    times: { frames: `${LIBREWXR_API}/public/weather-maps.json` },
    step: 10 * MINUTE,
    maxAge: 20 * MINUTE,
    attribution: LIBREWXR_ATTRIBUTION,
    opacity: 0.8,
    zIndex: 320
  },
  {
    id: 'lightning',
    source: { kind: 'strikes', url: `${LIBREWXR_API}/v2/lightning`, window: 30 * MINUTE },
    // The strikes of the last 2 hours, of any minute
    times: { delay: 0, history: 2 * HOUR },
    step: MINUTE,
    maxAge: MINUTE,
    attribution: LIBREWXR_ATTRIBUTION,
    opacity: 1,
    zIndex: 330
  }
];

export const OVERLAY_IDS = MAP_OVERLAYS.map((overlay) => overlay.id);

export const findOverlay = (id: OverlayId): MapOverlay => MAP_OVERLAYS.find((overlay) => overlay.id === id)!;

/** Overlays from the URL query: ?layers=clouds (unknown ones are ignored) */
export function parseOverlays(query: Record<string, unknown>): OverlayId[] {
  const raw = Array.isArray(query.layers) ? query.layers[0] : query.layers;
  if (typeof raw !== 'string') return [];
  const ids = raw.split(',');
  return OVERLAY_IDS.filter((id) => ids.includes(id));
}

/** Query value of the overlays (undefined: none) */
export const overlaysQuery = (ids: OverlayId[]): string | undefined =>
  ids.length ? OVERLAY_IDS.filter((id) => ids.includes(id)).join(',') : undefined;

/** Times (ms since epoch) of the first and latest image */
export interface TimeRange {
  start: number;
  end: number;
}

/**
 * Time range of a layer from its WMS capabilities. The time dimension is a list of times and
 * intervals ("start/end/period").
 */
export function parseTimeRange(xml: string): TimeRange | null {
  const value = xml.match(/<Dimension\b[^>]*\bname="time"[^>]*>([^<]*)</i)?.[1].trim();
  if (!value) return null;
  const items = value.split(',');
  const start = Date.parse(items[0].split('/')[0]);
  const last = items[items.length - 1].split('/');
  const end = Date.parse(last.length > 1 ? last[1] : last[0]);
  return Number.isFinite(start) && Number.isFinite(end) && end >= start ? { start, end } : null;
}

/** Time range of the past radar frames of a Rain Viewer style weather-maps.json */
export function parseFrames(json: string): TimeRange | null {
  let times: number[];
  try {
    const data = JSON.parse(json) as { radar?: { past?: { time?: unknown }[] } };
    times = (data.radar?.past ?? []).map((frame) => Number(frame.time) * 1000).filter(Number.isFinite);
  } catch {
    return null;
  }
  return times.length ? { start: Math.min(...times), end: Math.max(...times) } : null;
}

/**
 * Time of the image to show for a time: the closest one up to the latest image, if it's within
 * the overlay's maxAge. Null: no image for the time.
 */
export function overlayTime(
  overlay: Pick<MapOverlay, 'step' | 'maxAge'>,
  range: TimeRange,
  time: number
): number | null {
  if (time < range.start - overlay.maxAge) return null;
  const steps = Math.round((Math.min(time, range.end) - range.start) / overlay.step);
  const image = range.start + Math.max(0, steps) * overlay.step;
  return Math.abs(time - image) <= overlay.maxAge ? image : null;
}

/** Capabilities are fetched again after this time (new images) */
const RANGE_TTL = 5 * MINUTE;

const ranges = new Map<OverlayId, { fetched: number; range: Promise<TimeRange | null> }>();

/** Computed time range of a layer with an image every step (see MapOverlay.times) */
export function scheduledRange(step: number, delay: number, history: number, now: number): TimeRange {
  const end = Math.floor((now - delay) / step) * step;
  return { start: end - history, end };
}

/** Time range of an overlay (from a service: cached for a few minutes) */
export function loadTimeRange(overlay: MapOverlay, now = Date.now()): Promise<TimeRange | null> {
  const times = overlay.times;
  if ('delay' in times) return Promise.resolve(scheduledRange(overlay.step, times.delay, times.history, now));
  const cached = ranges.get(overlay.id);
  if (cached && now - cached.fetched < RANGE_TTL) return cached.range;
  const [url, parse] = 'frames' in times ? [times.frames, parseFrames] : [times.capabilities, parseTimeRange];
  const range = fetch(url)
    .then((response) => {
      if (!response.ok) throw new Error(`${overlay.id}: HTTP ${response.status}`);
      return response.text();
    })
    .then(parse)
    .catch((error) => {
      console.error(error);
      // Try again with the next request
      ranges.delete(overlay.id);
      return null;
    });
  ranges.set(overlay.id, { fetched: now, range });
  return range;
}

/** WMS time parameter, e.g. 2026-12-07T06:00:00Z */
export const wmsTime = (time: number): string => new Date(time).toISOString().replace('.000Z', 'Z');

/** Infrared brightness of warm ground (below: transparent) and of the coldest clouds (opaque) */
const CLOUD_LOW = 90;
const CLOUD_HIGH = 200;
/** Opacity of the densest clouds: the map stays visible underneath */
const CLOUD_MAX_ALPHA = 0.8;
/** Color of the clouds: grey-blue (white clouds would vanish on the light base map), dense ones darker */
const CLOUD_THIN = [176, 186, 200];
const CLOUD_DENSE = [86, 100, 122];

/**
 * Turn the pixels of a greyscale infrared image (RGBA) into clouds on a transparent background,
 * in place: the brighter (colder) a pixel, the more opaque and darker its cloud.
 */
export function cloudPixels(data: Uint8ClampedArray): void {
  for (let i = 0; i < data.length; i += 4) {
    const level = (data[i] - CLOUD_LOW) / (CLOUD_HIGH - CLOUD_LOW);
    if (level <= 0 || data[i + 3] === 0) {
      data[i + 3] = 0;
      continue;
    }
    const v = Math.min(1, level);
    data[i] = CLOUD_THIN[0] + (CLOUD_DENSE[0] - CLOUD_THIN[0]) * v;
    data[i + 1] = CLOUD_THIN[1] + (CLOUD_DENSE[1] - CLOUD_THIN[1]) * v;
    data[i + 2] = CLOUD_THIN[2] + (CLOUD_DENSE[2] - CLOUD_THIN[2]) * v;
    // Thin clouds fade in: no hard edge at the threshold
    data[i + 3] = (data[i + 3] * CLOUD_MAX_ALPHA * v ** 0.6) | 0;
  }
}

/** A lightning strike */
export interface Strike {
  lat: number;
  lon: number;
  /** Time (ms since epoch) */
  time: number;
}

/** Area of the map: west, south, east, north (degrees) */
export type Bbox = [number, number, number, number];

/** LibreWXR keeps the strikes of the last 2 hours (its minutes parameter is clamped to that) */
const STRIKES_MAX_MINUTES = 120;

/**
 * URL of the strikes of an area from a time back to `from`: the endpoint only takes a number of
 * minutes back from now
 */
export function strikesUrl(url: string, bbox: Bbox, from: number, now: number): string {
  const minutes = Math.min(STRIKES_MAX_MINUTES, Math.max(1, Math.ceil((now - from) / MINUTE)));
  const area = bbox.map((value) => value.toFixed(2)).join(',');
  return `${url}?bbox=${area}&minutes=${minutes}`;
}

/** Strikes of a GeoJSON response in the window (from, to] */
export function parseStrikes(json: unknown, from: number, to: number): Strike[] {
  const features = (json as { features?: unknown })?.features;
  if (!Array.isArray(features)) return [];
  const strikes: Strike[] = [];
  for (const feature of features as { properties?: { utc?: unknown }; geometry?: { coordinates?: unknown } }[]) {
    const time = Date.parse(String(feature?.properties?.utc));
    const [lon, lat] = (Array.isArray(feature?.geometry?.coordinates) ? feature.geometry.coordinates : []) as number[];
    if (time > from && time <= to && Number.isFinite(lat) && Number.isFinite(lon)) strikes.push({ lat, lon, time });
  }
  return strikes;
}
