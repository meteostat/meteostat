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
let layer: import('leaflet').LayerGroup | null = null;
/** Zoom level at which single stations are shown */
const STATION_ZOOM = 9;
const WORLD: { center: [number, number]; zoom: number } = { center: [28, 10], zoom: 2 };
/** Dots grow while zooming in: small enough for the whole world, large enough to hit */
const radius = (zoom: number) => Math.min(7, 1 + zoom * 0.65);

function dot(station: StationRecord, lon: number, selected = false) {
  const size = radius(map!.getZoom());
  const marker = L!.circleMarker([station.lat, lon], {
    radius: selected ? size + 4 : size,
    weight: selected ? 3 : size > 4 ? 1 : 0,
    color: selected ? '#0f1b2d' : '#fff',
    fillColor: station.active ? recordColor(station.years) : INACTIVE_COLOR,
    fillOpacity: selected ? 1 : 0.85,
    bubblingMouseEvents: false
  });
  marker.bindTooltip(document.createTextNode(station.name) as unknown as HTMLElement, {
    direction: 'top',
    offset: [0, -6]
  });
  marker.on('click', () => emit('select', station));
  return marker;
}

/** The stations in view, on one canvas */
function render() {
  if (!L || !map || !layer) return;
  layer.clearLayers();
  const bounds = map.getBounds().pad(0.15);
  const [west, east] = [bounds.getWest(), bounds.getEast()];
  // Stations with a long record on top
  for (const station of ordered) {
    if (station.lat < bounds.getSouth() || station.lat > bounds.getNorth()) continue;
    // The map can show several copies of the world
    for (let lon = station.lon + Math.ceil((west - station.lon) / 360) * 360; lon <= east; lon += 360) {
      layer.addLayer(dot(station, lon));
    }
  }
  if (props.selected) {
    // On the copy of the world in view
    const lon = props.selected.lon + Math.round((map.getCenter().lng - props.selected.lon) / 360) * 360;
    layer.addLayer(dot(props.selected, lon, true));
  }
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
watch(() => props.selected, render);

let observer: ResizeObserver | null = null;
onMounted(async () => {
  L = await useLeaflet();
  if (!element.value) return;
  map = L.map(element.value, {
    minZoom: 1,
    maxZoom: 14,
    // Small dots are easier to hit with some tolerance
    renderer: L.canvas({ tolerance: 5 }),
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
  map.on('click', () => emit('select', null));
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
