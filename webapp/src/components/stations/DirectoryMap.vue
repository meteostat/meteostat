<template>
  <div ref="element" class="directory-map" role="region" :aria-label="label" />
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';
import useLeaflet, { TILE_ATTRIBUTION, TILE_MAX_ZOOM, TILE_URL } from '~/utils/leaflet';
import 'leaflet/dist/leaflet.css';
import { coreBounds, INACTIVE_COLOR, onMap, recordColor, type Bounds, type StationRecord } from './directory';

/** Map of the stations found: dots in the colour of the length of their record */
const props = defineProps<{ stations: StationRecord[]; selected: StationRecord | null; label: string }>();
const emit = defineEmits<{ select: [station: StationRecord | null]; move: [bounds: Bounds | null] }>();

const element = ref<HTMLElement>();
let L: typeof import('leaflet') | null = null;
let map: import('leaflet').Map | null = null;
let layer: import('leaflet').LayerGroup | null = null;
let selection: import('leaflet').CircleMarker | null = null;
let tooltip: import('leaflet').Tooltip | null = null;
/** Zoom level at which single stations are shown */
const STATION_ZOOM = 9;
/** Area drawn around the view, relative to its size */
const PADDING = 0.5;
const WORLD: { center: [number, number]; zoom: number } = { center: [28, 10], zoom: 2 };
/** Dots grow while zooming in: small enough for the whole world, large enough to hit */
const radius = (zoom: number) => Math.min(7, 1 + zoom * 0.65);

/** A drawn station, on one of the copies of the world in view */
interface Dot {
  station: StationRecord;
  position: [lat: number, lon: number];
}
let dots: Dot[] = [];

function marker({ station, position }: Dot, options: import('leaflet').CircleMarkerOptions) {
  return L!.circleMarker(position, {
    fillColor: station.active ? recordColor(station.years) : INACTIVE_COLOR,
    // Pointer events are handled once for all dots, see `nearest`
    interactive: false,
    ...options
  });
}

/** The stations in view, on one canvas */
function render() {
  if (!L || !map || !layer) return;
  const size = radius(map.getZoom());
  const view = map.getBounds().pad(PADDING);
  const [west, east] = [view.getWest(), view.getEast()];
  const [south, north] = [onMap(view.getSouth()), onMap(view.getNorth())];
  dots = [];
  for (const station of ordered) {
    const lat = onMap(station.lat);
    if (lat < south || lat > north) continue;
    // The map can show several copies of the world
    for (let lon = station.lon + Math.ceil((west - station.lon) / 360) * 360; lon <= east; lon += 360) {
      dots.push({ station, position: [lat, lon] });
    }
  }
  layer.clearLayers();
  for (const dot of dots) {
    layer.addLayer(marker(dot, { radius: size, weight: size > 4 ? 1 : 0, color: '#fff', fillOpacity: 0.85 }));
  }
  highlight();
}

/** The selected station, on the copy of the world in view */
function highlight() {
  selection?.remove();
  selection = null;
  const station = props.selected;
  if (!map || !station) return;
  const lon = station.lon + Math.round((map.getCenter().lng - station.lon) / 360) * 360;
  selection = marker(
    { station, position: [onMap(station.lat), lon] },
    { radius: radius(map.getZoom()) + 4, weight: 3, color: '#0f1b2d', fillOpacity: 1 }
  ).addTo(map);
}

/** The dot closest to the pointer, with some tolerance as they are small */
function nearest({ containerPoint }: import('leaflet').LeafletMouseEvent): Dot | null {
  const reach = radius(map!.getZoom()) + 6;
  const min = map!.containerPointToLatLng(containerPoint.add([-reach, reach]));
  const max = map!.containerPointToLatLng(containerPoint.add([reach, -reach]));
  let found: Dot | null = null;
  let closest = reach;
  for (const dot of dots) {
    const [lat, lon] = dot.position;
    if (lat < min.lat || lat > max.lat || lon < min.lng || lon > max.lng) continue;
    const distance = map!.latLngToContainerPoint(dot.position).distanceTo(containerPoint);
    if (distance > closest) continue;
    found = dot;
    closest = distance;
  }
  return found;
}

function hover(event: import('leaflet').LeafletMouseEvent) {
  const dot = event.originalEvent.buttons ? null : nearest(event);
  element.value!.style.cursor = dot ? 'pointer' : '';
  if (dot)
    tooltip!
      .setLatLng(dot.position)
      .setContent(document.createTextNode(dot.station.name) as never)
      .addTo(map!);
  else tooltip!.remove();
}

let ordered: StationRecord[] = [];
function rebuild() {
  ordered = [...props.stations].sort((a, b) => Number(a.active) - Number(b.active) || a.years - b.years);
  render();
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
onMounted(async () => {
  L = await useLeaflet();
  if (!element.value) return;
  map = L.map(element.value, {
    minZoom: 1,
    maxZoom: 14,
    // Only redrawn after moving: reaches beyond the view, and the map doesn't glide out of it
    renderer: L.canvas({ padding: PADDING }),
    inertia: false,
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
  layer = L.layerGroup().addTo(map);
  let resizing = false;
  /** The visitor has chosen an area: it changes with the size of the map */
  let chosen = false;
  map.on('moveend', () => {
    render();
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
  map.on('click', (event) => emit('select', nearest(event)?.station ?? null));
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
