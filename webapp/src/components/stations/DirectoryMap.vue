<template>
  <div ref="element" class="directory-map" role="region" :aria-label="label" />
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';
import useLeaflet, { TILE_ATTRIBUTION, TILE_MAX_ZOOM, TILE_URL } from '~/utils/leaflet';
import 'leaflet/dist/leaflet.css';
import { coreBounds, INACTIVE_COLOR, recordColor, type Bounds, type StationRecord } from './directory';

/** Map of the stations found: dots in the colour of the length of their record */
const props = defineProps<{ stations: StationRecord[]; selected: StationRecord | null; label: string }>();
const emit = defineEmits<{ select: [station: StationRecord | null]; move: [bounds: Bounds | null] }>();

const element = ref<HTMLElement>();
let L: typeof import('leaflet') | null = null;
let map: import('leaflet').Map | null = null;
let layer: import('leaflet').GridLayer | null = null;
let selection: import('leaflet').CircleMarker | null = null;
let tooltip: import('leaflet').Tooltip | null = null;
/** Zoom level at which single stations are shown */
const STATION_ZOOM = 9;
const WORLD: { center: [number, number]; zoom: number } = { center: [28, 10], zoom: 2 };
/** Dots grow while zooming in: small enough for the whole world, large enough to hit */
const radius = (zoom: number) => Math.min(7, 1 + zoom * 0.65);

const fillOf = (station: StationRecord) => (station.active ? recordColor(station.years) : INACTIVE_COLOR);

/** Width of the world in pixels at zoom level 0, like Leaflet's tiles */
const TILE = 256;
/** The stations with their position on the map at zoom level 0 */
let dots: Array<{ station: StationRecord; x: number; y: number }> = [];

/** Distance in pixels to the closest copy of a dot, as the world is repeated */
function offset(dot: { x: number; y: number }, x: number, y: number, scale: number): [dx: number, dy: number] {
  const world = TILE * scale;
  const dx = dot.x * scale - x;
  return [dx - Math.round(dx / world) * world, dot.y * scale - y];
}

/** The dots are drawn as tiles: nothing has to be drawn again when the map is moved */
const tiles = new WeakMap<HTMLCanvasElement, import('leaflet').Coords>();
function createTile(coords: import('leaflet').Coords): HTMLElement {
  const tile = document.createElement('canvas');
  tiles.set(tile, coords);
  drawTile(tile, coords);
  return tile;
}

function drawTile(tile: HTMLCanvasElement, coords: import('leaflet').Coords) {
  const density = window.devicePixelRatio || 1;
  // Also clears it
  tile.width = tile.height = TILE * density;
  const context = tile.getContext('2d')!;
  context.scale(density, density);
  context.globalAlpha = 0.85;
  context.strokeStyle = '#fff';
  const scale = 2 ** coords.z;
  const size = radius(coords.z);
  const reach = TILE / 2 + size + 1;
  for (const dot of dots) {
    const [dx, dy] = offset(dot, (coords.x + 0.5) * TILE, (coords.y + 0.5) * TILE, scale);
    if (Math.abs(dx) > reach || Math.abs(dy) > reach) continue;
    context.beginPath();
    context.arc(TILE / 2 + dx, TILE / 2 + dy, size, 0, 2 * Math.PI);
    context.fillStyle = fillOf(dot.station);
    context.fill();
    if (size > 4) context.stroke();
  }
}

function rebuild() {
  if (!L || !layer) return;
  dots = [...props.stations]
    // Stations with a long record on top
    .sort((a, b) => Number(a.active) - Number(b.active) || a.years - b.years)
    .map((station) => {
      const { x, y } = L!.CRS.EPSG3857.latLngToPoint(L!.latLng(station.lat, station.lon), 0);
      return { station, x, y };
    });
  // In place: new tiles would fade in with every letter typed in the search
  for (const tile of layer.getContainer()?.querySelectorAll('canvas') ?? []) drawTile(tile, tiles.get(tile)!);
  tooltip?.remove();
}

/** Position of a station on the copy of the world next to a longitude */
const near = (station: StationRecord, lon: number): [lat: number, lon: number] => [
  station.lat,
  station.lon + Math.round((lon - station.lon) / 360) * 360
];

function highlight() {
  selection?.remove();
  selection = null;
  if (!L || !map || !props.selected) return;
  selection = L.circleMarker(near(props.selected, map.getCenter().lng), {
    radius: radius(map.getZoom()) + 4,
    weight: 3,
    color: '#0f1b2d',
    fillColor: fillOf(props.selected),
    fillOpacity: 1,
    interactive: false
  }).addTo(map);
}

/** The station closest to the pointer, with some tolerance as the dots are small */
function nearest({ latlng }: import('leaflet').LeafletMouseEvent): StationRecord | null {
  const zoom = map!.getZoom();
  const { x, y } = map!.project(latlng, zoom);
  let found: StationRecord | null = null;
  let closest = radius(zoom) + 6;
  for (const dot of dots) {
    const distance = Math.hypot(...offset(dot, x, y, 2 ** zoom));
    if (distance > closest) continue;
    found = dot.station;
    closest = distance;
  }
  return found;
}

function hover(event: import('leaflet').LeafletMouseEvent) {
  const station = event.originalEvent.buttons ? null : nearest(event);
  element.value!.style.cursor = station ? 'pointer' : '';
  if (!station) return tooltip!.remove();
  tooltip!
    .setLatLng(near(station, event.latlng.lng))
    .setContent(document.createTextNode(station.name) as unknown as HTMLElement)
    .addTo(map!);
}

/** Leaflet ignores a new target while it's still zooming to another */
let zooming = false;

/** The page moves the map, not the visitor */
let moving = false;
function moveTo(action: () => void) {
  if (zooming) {
    map?.once('moveend', () => moveTo(action));
    return;
  }
  moving = true;
  try {
    action();
  } finally {
    moving = false;
  }
  emit('move', null);
}

/** Show all given stations */
function fit(stations: StationRecord[]) {
  if (!L || !map || !stations.length) return;
  // Countries across the date line (e.g. Fiji): on the side where most stations are
  const reference = stations.map((s) => s.lon).sort((a, b) => a - b)[Math.floor(stations.length / 2)];
  const points = stations.map(({ lat, lon }): [number, number] => [
    lat,
    lon + Math.round((reference - lon) / 360) * 360
  ]);
  const fits = (bounds: import('leaflet').LatLngBounds) =>
    map!.getBoundsZoom(bounds, false, L!.point(60, 60)) >= WORLD.zoom;
  let bounds = L.latLngBounds(points);
  if (!fits(bounds)) {
    const { south, west, north, east } = coreBounds(points);
    // All over the world
    if (east - west > 270 && north - south > 90) return world();
    bounds = L.latLngBounds([south, west], [north, east]);
  }
  if (!fits(bounds)) moveTo(() => map!.setView(bounds.getCenter(), WORLD.zoom, { animate: false }));
  else moveTo(() => map!.fitBounds(bounds, { padding: [30, 30], maxZoom: STATION_ZOOM, animate: false }));
}
function show(station: StationRecord) {
  moveTo(() => map?.setView([station.lat, station.lon], Math.max(map.getZoom(), STATION_ZOOM), { animate: false }));
}
const world = () => moveTo(() => map?.setView(WORLD.center, WORLD.zoom, { animate: false }));

/** Before the map is ready: the last target is shown then */
let pending: (() => void) | null = null;
function whenReady(action: () => void) {
  if (map) action();
  else pending = action;
}
defineExpose({
  fit: (stations: StationRecord[]) => whenReady(() => fit(stations)),
  show: (station: StationRecord) => whenReady(() => show(station)),
  world: () => whenReady(world)
});

watch(() => props.stations, rebuild);
watch(() => props.selected, highlight);

let observer: ResizeObserver | null = null;
let clicked: ReturnType<typeof setTimeout> | undefined;
onMounted(async () => {
  L = await useLeaflet();
  if (!element.value) return;
  map = L.map(element.value, {
    minZoom: 1,
    maxZoom: 14,
    // Only the observer below: otherwise a new size looks like the visitor had moved the map
    trackResize: false,
    worldCopyJump: true,
    maxBounds: [
      [-88, -720],
      [88, 720]
    ],
    maxBoundsViscosity: 1
  }).setView(WORLD.center, WORLD.zoom);
  map.attributionControl.setPrefix(false);
  L.tileLayer(TILE_URL, { maxZoom: TILE_MAX_ZOOM, attribution: TILE_ATTRIBUTION }).addTo(map);
  layer = new (L.GridLayer.extend({ createTile }))() as import('leaflet').GridLayer;
  layer.addTo(map);
  let resizing = false;
  /** The visitor has chosen an area: it changes with the size of the map */
  let chosen = false;
  map.on('moveend', () => {
    highlight();
    if (moving) chosen = false;
    else if (!resizing) chosen = true;
    if (!chosen || moving) return;
    const bounds = map!.getBounds();
    emit('move', {
      south: bounds.getSouth(),
      west: bounds.getWest(),
      north: bounds.getNorth(),
      east: bounds.getEast()
    });
  });
  map.on('zoomanim', () => (zooming = true));
  map.on('zoomend', () => (zooming = false));
  tooltip = L.tooltip({ direction: 'top', offset: [0, -6] });
  // Not with a double click, which zooms in
  let before: StationRecord | null = null;
  map.on('click', (event) => {
    if (event.originalEvent.detail > 1) return;
    const station = nearest(event);
    before = props.selected;
    clicked = setTimeout(() => emit('select', station), 250);
  });
  map.on('dblclick', () => {
    clearTimeout(clicked);
    // The second click may have been slower
    emit('select', before);
  });
  map.on('mousemove', hover);
  map.on('mouseout movestart', () => tooltip?.remove());
  observer = new ResizeObserver(() => {
    resizing = true;
    map?.invalidateSize({ animate: false });
    resizing = false;
  });
  observer.observe(element.value);
  rebuild();
  pending?.();
  pending = null;
});
onBeforeUnmount(() => {
  clearTimeout(clicked);
  observer?.disconnect();
  map?.remove();
  map = null;
});
</script>

<style lang="scss" scoped>
.directory-map {
  // Below the page's dropdowns and sticky bars
  z-index: 0;
  width: 100%;
  height: 100%;
  background: #e8eef3;
}
</style>
