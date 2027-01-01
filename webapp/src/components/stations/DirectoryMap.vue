<template>
  <div ref="element" class="directory-map" role="region" :aria-label="label" />
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';
import Supercluster from 'supercluster';
import useLeaflet, { TILE_ATTRIBUTION, TILE_MAX_ZOOM, TILE_URL } from '~/utils/leaflet';
import 'leaflet/dist/leaflet.css';
import { coreBounds, recordColor, type Bounds, type StationRecord } from './directory';

/** Map of the stations found: clusters, and dots in the colour of the length of their record */
const props = defineProps<{ stations: StationRecord[]; selected: StationRecord | null; label: string }>();
const emit = defineEmits<{ select: [station: StationRecord | null]; move: [bounds: Bounds | null] }>();

const element = ref<HTMLElement>();
let L: typeof import('leaflet') | null = null;
let map: import('leaflet').Map | null = null;
let layer: import('leaflet').LayerGroup | null = null;
let index: Supercluster<{ i: number }> | null = null;
/** Single stations are shown from this zoom level */
const CLUSTER_MAX_ZOOM = 8;
const WORLD: { center: [number, number]; zoom: number } = { center: [28, 10], zoom: 2 };

function rebuild() {
  index = new Supercluster<{ i: number }>({ radius: 72, maxZoom: CLUSTER_MAX_ZOOM });
  index.load(
    props.stations.map((station, i) => ({
      type: 'Feature',
      properties: { i },
      geometry: { type: 'Point', coordinates: [station.lon, station.lat] }
    }))
  );
  render();
}

const compact = (count: number) => (count < 1000 ? String(count) : `${(count / 1000).toFixed(count < 9950 ? 1 : 0)}k`);

function dot(station: StationRecord, lon: number, selected: boolean) {
  const color = recordColor(station.years);
  const marker = L!.circleMarker([station.lat, lon], {
    radius: selected ? 10 : 6.5,
    weight: selected ? 3 : 1.5,
    color: selected ? '#0f1b2d' : '#fff',
    // Closed stations: only an outline
    fillColor: station.active ? color : '#fff',
    fillOpacity: 1,
    ...(station.active || selected ? {} : { color, weight: 2.5, radius: 5.5 }),
    bubblingMouseEvents: false
  });
  marker.bindTooltip(document.createTextNode(station.name) as unknown as HTMLElement, {
    direction: 'top',
    offset: [0, -6]
  });
  marker.on('click', () => emit('select', station));
  return marker;
}

function render() {
  if (!L || !map || !layer || !index) return;
  layer.clearLayers();
  const bounds = map.getBounds().pad(0.15);
  const zoom = Math.round(map.getZoom());
  const [west, east] = [bounds.getWest(), bounds.getEast()];
  const latitudes = [Math.max(-90, bounds.getSouth()), Math.min(90, bounds.getNorth())];
  // The map can show several copies of the world
  for (let world = Math.floor((west + 180) / 360); world <= Math.floor((east + 180) / 360); world++) {
    const shift = world * 360;
    const box: [number, number, number, number] = [
      Math.max(-180, west - shift),
      latitudes[0],
      Math.min(180, east - shift),
      latitudes[1]
    ];
    if (box[0] >= box[2]) continue;
    for (const feature of index.getClusters(box, zoom)) {
      const [lon, lat] = feature.geometry.coordinates;
      const { properties } = feature;
      if (!('cluster' in properties)) {
        layer.addLayer(dot(props.stations[(properties as { i: number }).i], lon + shift, false));
        continue;
      }
      const { point_count: count, cluster_id: id } = properties as { point_count: number; cluster_id: number };
      const size = Math.round(26 + Math.min(26, Math.log2(count) * 2.6));
      const icon = L.divIcon({
        className: 'directory-cluster',
        html: `<span>${compact(count)}</span>`,
        iconSize: [size, size]
      });
      const marker = L.marker([lat, lon + shift], { icon, alt: String(count) });
      marker.on('click', () =>
        map!.setView([lat, lon + shift], Math.min(index!.getClusterExpansionZoom(id), CLUSTER_MAX_ZOOM + 1))
      );
      layer.addLayer(marker);
    }
  }
  if (props.selected) {
    // On the copy of the world in view
    const lon = props.selected.lon + Math.round((map.getCenter().lng - props.selected.lon) / 360) * 360;
    layer.addLayer(dot(props.selected, lon, true));
  }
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
  else moveTo(() => map!.fitBounds(bounds, { padding: [30, 30], maxZoom: 9, animate: false }));
}
function show(station: StationRecord) {
  moveTo(() =>
    map?.setView([station.lat, station.lon], Math.max(map.getZoom(), CLUSTER_MAX_ZOOM + 1), { animate: false })
  );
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

<style lang="scss">
.directory-cluster {
  display: grid;
  place-items: center;
  border: 2px solid #fff;
  border-radius: 50%;
  background: rgba(6, 120, 190, 0.9);
  box-shadow: 0 2px 6px rgba(15, 27, 45, 0.25);
  color: #fff;
  font-size: 0.72rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;

  &:hover,
  &:focus-visible {
    background: #04456f;
  }
}
</style>
