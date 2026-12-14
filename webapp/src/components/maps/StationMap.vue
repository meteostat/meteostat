<template>
  <div
    ref="map"
    class="station-map"
  />
</template>

<script lang="ts">
import { defineComponent, type PropType } from 'vue';
import Supercluster from 'supercluster';
import useLeaflet, { TILE_URL, TILE_ATTRIBUTION, TILE_MAX_ZOOM } from '~/utils/leaflet';
import '../../../node_modules/leaflet/dist/leaflet.css';
import '~/style/weather-icons/css/weather-icons-meteostat.css';
import type { MapPoint } from './observations';
import type { MapBounds } from './stationList';
import { colorOf, formatValue, textColorOn, type MapParameter, type UnitSystem } from './parameters';
import { MIN_ZOOM, MAX_ZOOM, DEFAULT_VIEW, sameView, wrapLon, type MapMarker, type MapView } from './view';
import { addCaption, type MapCaption } from './caption';
import { CONDITION_GROUPS, conditionGroup, conditionIcon } from '~/utils/conditions';
import { flagUrl } from '~/utils/flags';
import {
  MAP_OVERLAYS,
  loadTimeRange,
  overlayTime,
  parseStrikes,
  strikesUrl,
  wmsTime,
  type MapOverlay,
  type OverlayId
} from './overlays';

type Leaflet = typeof import('leaflet');

interface PointProps {
  index: number;
  value: number;
}

interface ClusterProps {
  sum: number;
  count: number;
  /** Categorical parameters: number of stations per group */
  groups: Record<string, number>;
}

/** How a cluster summarizes its stations (for its title) */
export type ClusterAggregate = 'average' | 'mostCommon';

/** Clusters are formed up to this zoom level; at the highest zoom level every station is shown */
const CLUSTER_MAX_ZOOM = MAX_ZOOM - 1;

/** An overlay layer and the time of its image */
interface OverlaySlot {
  layer: import('leaflet').TileLayer;
  time: number;
  attribution: string;
  /** The attribution is shown (once the layer is visible) */
  attributed: boolean;
}

interface OverlayState {
  /** Layer on the map */
  shown: OverlaySlot | null;
  /** Layer of another time, invisible until its tiles are loaded (no flicker) */
  pending: OverlaySlot | null;
  /** Number of the latest update: older ones that finish later are ignored */
  request: number;
}

interface Handles {
  leaflet: Leaflet | null;
  map: import('leaflet').Map | null;
  layer: import('leaflet').LayerGroup | null;
  index: Supercluster<PointProps, ClusterProps> | null;
  /** Points of the current index */
  points: MapPoint[];
  /** The map is moving to the `view` prop: don't report that move back */
  following: boolean;
  /** One tooltip for all markers: opens on hover and keyboard focus */
  tooltip: import('leaflet').Tooltip | null;
  /** Marker the tooltip belongs to */
  hovered: import('leaflet').Marker | null;
  /** Pin of the `marker` prop */
  pin: import('leaflet').Marker | null;
  /** Marker of the `highlighted` station, above the others */
  highlight: import('leaflet').Marker | null;
  overlays: Partial<Record<OverlayId, OverlayState>>;
  /** Tile layer classes of the overlays that change their pixels (created once Leaflet is loaded) */
  PixelLayers: Partial<Record<OverlayId, PixelLayerClass>>;
  /** Lightning strikes on the map (dots on a canvas) */
  strikes: {
    layer: import('leaflet').LayerGroup | null;
    renderer: import('leaflet').Canvas | null;
    /** Attribution shown with the strikes */
    attribution: string | null;
    /** Request of the strikes in progress (aborted by a newer one) */
    request: AbortController | null;
  };
}

type PixelLayerClass = new (url: string, options: import('leaflet').WMSOptions) => import('leaflet').TileLayer.WMS;

const ESCAPES: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
const esc = (value: string): string => value.replace(/[&<>"']/g, (c) => ESCAPES[c]);

/** Logo in the bar at the bottom of map images (same as the navbar's) */
const LOGO_URL = '/assets/images/logo.svg';

function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = () => reject(new Error(`${src} failed to load`));
    image.src = src;
  });
}

/** Height of a station marker (see .map-station) */
const STATION_HEIGHT = 22;

/** Strikes are loaded once the map and time rest this long (they change in bursts while loading) */
const STRIKES_DELAY = 300;

/**
 * WMS tile layer that changes the pixels of its images, e.g. turns the greyscale infrared image
 * into clouds on a transparent background (see cloudPixels): the tiles are canvases
 */
function pixelLayerClass(L: Leaflet, pixels: (data: Uint8ClampedArray) => void): PixelLayerClass {
  return L.TileLayer.WMS.extend({
    createTile(
      this: import('leaflet').TileLayer.WMS,
      coords: import('leaflet').Coords,
      done: import('leaflet').DoneCallback
    ) {
      const size = this.getTileSize();
      const canvas = document.createElement('canvas') as HTMLCanvasElement & { complete?: boolean };
      canvas.width = size.x;
      canvas.height = size.y;
      // Leaflet discards tiles that aren't complete when the zoom changes (as it does for images)
      canvas.complete = false;
      const image = new Image();
      image.crossOrigin = 'anonymous';
      image.onload = () => {
        const context = canvas.getContext('2d', { willReadFrequently: true });
        if (context) {
          context.drawImage(image, 0, 0, size.x, size.y);
          const data = context.getImageData(0, 0, size.x, size.y);
          pixels(data.data);
          context.putImageData(data, 0, 0);
        }
        canvas.complete = true;
        done(undefined, canvas);
      };
      image.onerror = () => {
        canvas.complete = true;
        done(new Error('Overlay tile failed to load'), canvas);
      };
      image.src = this.getTileUrl(coords);
      return canvas;
    }
  }) as unknown as PixelLayerClass;
}

/** A mouse or similar pointer is available (not only touch) */
const canHover = (): boolean => typeof matchMedia === 'undefined' || matchMedia('(hover: hover)').matches;

export default defineComponent({
  name: 'StationMap',

  props: {
    /** Stations and their values at the selected time */
    points: {
      type: Array as PropType<MapPoint[]>,
      required: true
    },
    parameter: {
      type: Object as PropType<MapParameter>,
      required: true
    },
    units: {
      type: String as PropType<UnitSystem>,
      default: 'metric'
    },
    locale: {
      type: String,
      default: 'en'
    },
    /** Values with the decimals of the station details (the parameter's detailDigits) */
    decimals: {
      type: Boolean,
      default: false
    },
    /** Cluster radius in pixels (station density) */
    clusterRadius: {
      type: Number,
      default: 60
    },
    /** Center and zoom; the map follows changes (e.g. back/forward in the browser) */
    view: {
      type: Object as PropType<MapView>,
      default: () => DEFAULT_VIEW
    },
    /** Highlighted location (pin), e.g. of the station or place the map was opened from */
    marker: {
      type: Object as PropType<MapMarker | null>,
      default: null
    },
    /** Weather overlays (satellite clouds, radar, ...) */
    overlays: {
      type: Array as PropType<OverlayId[]>,
      default: () => []
    },
    /** Selected time (ms since epoch): the overlays show their image closest to it */
    time: {
      type: Number as PropType<number | null>,
      default: null
    },
    /** Width (px) of a panel covering the map's right edge: excluded from the emitted bounds */
    insetRight: {
      type: Number,
      default: 0
    },
    /** Station ID that is highlighted */
    selected: {
      type: String as PropType<string | null>,
      default: null
    },
    /** Station ID to point out on top of everything (e.g. hovered in the station list) */
    highlighted: {
      type: String as PropType<string | null>,
      default: null
    },
    /** Title of a cluster marker, e.g. "{count} weather stations (average)" */
    clusterTitle: {
      type: Function as PropType<(count: number, aggregate: ClusterAggregate) => string>,
      default: (count: number) => `${count}`
    },
    /** Name of a weather condition code (categorical parameter) */
    conditionName: {
      type: Function as PropType<(code: number) => string>,
      default: (code: number) => String(code)
    },
    /** Name of a weather condition group (clusters of a categorical parameter) */
    groupName: {
      type: Function as PropType<(id: string) => string>,
      default: (id: string) => id
    }
  },

  /**
   * overlay-time: (id, time of the image shown or null if there's none for the selected time)
   * bounds: visible area (MapBounds), after every move or resize
   */
  emits: ['select', 'move', 'overlay-time', 'bounds'],

  setup() {
    // Leaflet and the cluster index stay out of Vue's reactivity (plain object, set in mounted)
    const h: Handles = {
      leaflet: null,
      map: null,
      layer: null,
      index: null,
      points: [],
      following: false,
      tooltip: null,
      hovered: null,
      pin: null,
      highlight: null,
      overlays: {},
      PixelLayers: {},
      strikes: { layer: null, renderer: null, attribution: null, request: null }
    };
    return { h };
  },

  watch: {
    points() {
      this.rebuild();
    },
    clusterRadius() {
      this.rebuild();
    },
    units() {
      this.render();
    },
    decimals() {
      this.render();
    },
    selected() {
      this.render();
    },
    highlighted() {
      this.drawHighlight();
    },
    marker() {
      this.drawPin();
    },
    overlays() {
      this.updateOverlays();
    },
    time() {
      this.updateOverlays();
    },
    insetRight() {
      this.emitBounds();
    },
    view(view: MapView) {
      const current = this.currentView();
      if (!this.h.map || !current || sameView(view, current)) return;
      // Without animation: moveend fires once, at the new view (an animated move ends at an
      // intermediate view that would be written back to the URL)
      this.h.following = true;
      try {
        this.h.map.setView([view.lat, view.lon], view.zoom, { animate: false });
      } finally {
        this.h.following = false;
      }
    }
  },

  async mounted() {
    const L = await useLeaflet();
    // Unmounted while Leaflet was loading
    if (!this.$refs.map) return;
    this.h.leaflet = L;

    const map = L.map(this.$refs.map as HTMLElement, {
      minZoom: MIN_ZOOM,
      maxZoom: MAX_ZOOM,
      worldCopyJump: true,
      zoomControl: false,
      // Keep the poles out of view: there are no tiles beyond ±85°
      maxBounds: [
        [-85, -720],
        [85, 720]
      ],
      maxBoundsViscosity: 1
    }).setView([this.view.lat, this.view.lon], this.view.zoom);
    map.attributionControl.setPrefix(false);
    L.control.zoom({ position: 'topright' }).addTo(map);

    L.tileLayer(TILE_URL, {
      maxZoom: TILE_MAX_ZOOM,
      attribution: TILE_ATTRIBUTION
    }).addTo(map);

    // Weather overlays: above the base map, below the markers
    for (const overlay of MAP_OVERLAYS) {
      const pane = map.createPane(`overlay-${overlay.id}`);
      pane.style.zIndex = String(overlay.zIndex);
      pane.style.pointerEvents = 'none';
    }

    this.h.layer = L.layerGroup().addTo(map);
    this.h.map = map;
    this.h.tooltip = L.tooltip({ direction: 'top', opacity: 1, className: 'map-tip' });
    // The markers under the tooltip move: hide it until the next hover
    map.on('movestart zoomstart', () => this.hideTooltip());
    map.on('moveend', () => {
      this.render();
      // Strikes are loaded for the visible area
      for (const overlay of MAP_OVERLAYS) if (overlay.source.kind === 'strikes') this.updateOverlay(overlay);
      if (!this.h.following) this.$emit('move', this.currentView());
      this.emitBounds();
    });
    map.on('resize', () => this.emitBounds());
    map.on('click', () => this.$emit('select', null));

    this.rebuild();
    this.drawPin();
    this.updateOverlays();
    this.emitBounds();
  },

  beforeUnmount() {
    this.hideTooltip();
    this.h.strikes.request?.abort();
    this.h.highlight = null;
    this.h.map?.remove();
    this.h.map = null;
  },

  methods: {
    updateOverlays() {
      for (const overlay of MAP_OVERLAYS) this.updateOverlay(overlay);
    },

    /** Show the overlay's image for the selected time, if it's enabled */
    async updateOverlay(overlay: MapOverlay) {
      if (!this.h.map) return;
      const state = (this.h.overlays[overlay.id] ??= { shown: null, pending: null, request: 0 });
      const request = ++state.request;
      const time = this.time;
      let image: number | null = null;
      if (this.overlays.includes(overlay.id) && time !== null) {
        const range = await loadTimeRange(overlay);
        if (request !== state.request || !this.h.map) return;
        image = range ? overlayTime(overlay, range, time) : null;
        this.$emit('overlay-time', overlay.id, image);
      }

      if (overlay.source.kind === 'strikes') {
        await this.drawStrikes(overlay, image, () => request === state.request);
        return;
      }

      if (image === null) {
        this.removeSlot(state.pending);
        this.removeSlot(state.shown);
        state.pending = state.shown = null;
        return;
      }
      if (state.pending?.time === image) return;
      this.removeSlot(state.pending);
      state.pending = null;
      if (state.shown?.time === image) return;

      const slot: OverlaySlot = {
        layer: this.overlayLayer(overlay, image),
        time: image,
        attribution: overlay.attribution,
        attributed: false
      };
      state.pending = slot;
      slot.layer.once('load', () => {
        if (state.pending !== slot) return;
        slot.layer.setOpacity(overlay.opacity);
        this.removeSlot(state.shown);
        this.h.map?.attributionControl.addAttribution(slot.attribution);
        slot.attributed = true;
        state.shown = slot;
        state.pending = null;
      });
      slot.layer.addTo(this.h.map);
    },

    /** Tile layer of an overlay image (invisible until it's loaded) */
    overlayLayer(overlay: MapOverlay, time: number): import('leaflet').TileLayer {
      const L = this.h.leaflet!;
      const { source } = overlay;
      const common = {
        pane: `overlay-${overlay.id}`,
        opacity: 0
      };
      if (source.kind === 'strikes') throw new Error(`${overlay.id}: strikes have no tiles`);
      if (source.kind === 'tiles') {
        return L.tileLayer(source.url(time), { ...common, maxNativeZoom: source.maxZoom });
      }
      const options = {
        ...common,
        layers: source.layer,
        styles: source.style,
        format: 'image/png',
        transparent: true,
        version: '1.3.0',
        // Fewer, larger images: the services render each one on request
        tileSize: 512,
        // Not an option of Leaflet's: a WMS parameter
        time: wmsTime(time)
      } as import('leaflet').WMSOptions;
      if (overlay.pixels) {
        const Layer = (this.h.PixelLayers[overlay.id] ??= pixelLayerClass(L, overlay.pixels));
        return new Layer(source.url, options);
      }
      return L.tileLayer.wms(source.url, options);
    },

    /**
     * Load the lightning strikes of the visible area in the overlay's window up to a time and draw
     * them as dots, older ones fainter (null: remove them)
     */
    async drawStrikes(overlay: MapOverlay, time: number | null, current: () => boolean) {
      const { source } = overlay;
      const map = this.h.map;
      if (source.kind !== 'strikes' || !map) return;
      if (time === null) {
        this.h.strikes.request?.abort();
        this.clearStrikes();
        return;
      }

      await new Promise((resolve) => setTimeout(resolve, STRIKES_DELAY));
      if (!current() || !this.h.map) return;

      const area = this.h.map.getBounds().pad(0.1);
      const bbox: [number, number, number, number] = [
        Math.max(-180, area.getWest()),
        Math.max(-85, area.getSouth()),
        Math.min(180, area.getEast()),
        Math.min(85, area.getNorth())
      ];
      const from = time - source.window;
      this.h.strikes.request?.abort();
      const request = (this.h.strikes.request = new AbortController());
      let json: unknown;
      try {
        const response = await fetch(strikesUrl(source.url, bbox, from, Date.now()), { signal: request.signal });
        if (!response.ok) throw new Error(`${overlay.id}: HTTP ${response.status}`);
        json = await response.json();
      } catch (error) {
        if (!request.signal.aborted) console.error(error);
        return;
      }
      if (!current() || !this.h.map) return;

      const L = this.h.leaflet!;
      const renderer = (this.h.strikes.renderer ??= L.canvas({ pane: `overlay-${overlay.id}` }));
      const layer = L.layerGroup();
      for (const strike of parseStrikes(json, from, time)) {
        const opacity = 1 - (0.7 * (time - strike.time)) / source.window;
        L.circleMarker([strike.lat, strike.lon], {
          renderer,
          radius: 3,
          weight: 1,
          color: '#7a4a00',
          fillColor: '#ffd21f',
          opacity,
          fillOpacity: opacity,
          interactive: false
        }).addTo(layer);
      }
      this.clearStrikes();
      layer.addTo(this.h.map);
      this.h.map.attributionControl.addAttribution(overlay.attribution);
      this.h.strikes.layer = layer;
      this.h.strikes.attribution = overlay.attribution;
    },

    clearStrikes() {
      const strikes = this.h.strikes;
      strikes.layer?.remove();
      if (strikes.attribution) this.h.map?.attributionControl.removeAttribution(strikes.attribution);
      strikes.layer = null;
      strikes.attribution = null;
    },

    removeSlot(slot: OverlaySlot | null) {
      if (!slot) return;
      slot.layer.remove();
      if (slot.attributed) this.h.map?.attributionControl.removeAttribution(slot.attribution);
      slot.attributed = false;
    },

    /** Rebuild the cluster index for the current points */
    rebuild() {
      this.h.points = this.points;
      const categorical = !!this.parameter.categorical;
      const index = new Supercluster<PointProps, ClusterProps>({
        radius: this.clusterRadius,
        // Leaflet's tiles are 256px (supercluster assumes 512px): radius in screen pixels
        extent: 256,
        maxZoom: CLUSTER_MAX_ZOOM,
        map: (props) => {
          const group = categorical ? conditionGroup(props.value)?.id : undefined;
          return { sum: props.value, count: 1, groups: group ? { [group]: 1 } : {} };
        },
        reduce: (accumulated, props) => {
          accumulated.sum += props.sum;
          accumulated.count += props.count;
          // Copy: the accumulated object may share `groups` with a mapped point
          accumulated.groups = { ...accumulated.groups };
          for (const [group, count] of Object.entries(props.groups)) {
            accumulated.groups[group] = (accumulated.groups[group] ?? 0) + count;
          }
        }
      });
      index.load(
        this.h.points.map((point, i) => ({
          type: 'Feature',
          geometry: { type: 'Point', coordinates: [point.station.lon, point.station.lat] },
          properties: { index: i, value: point.value }
        }))
      );
      this.h.index = index;
      this.render();
    },

    /** Draw the clusters and stations in (and slightly around) the current view */
    render() {
      const { map, layer, index, leaflet: L } = this.h;
      if (!map || !layer || !index || !L) return;

      const bounds = map.getBounds().pad(0.25);
      const west = bounds.getWest();
      const east = bounds.getEast();
      const bbox: [number, number, number, number] =
        east - west >= 360
          ? [-180, Math.max(-85, bounds.getSouth()), 180, Math.min(85, bounds.getNorth())]
          : [wrapLon(west), Math.max(-85, bounds.getSouth()), wrapLon(east), Math.min(85, bounds.getNorth())];
      const zoom = Math.round(map.getZoom());
      const center = map.getCenter().lng;

      // The hovered marker is replaced (e.g. other time step): its tooltip would be outdated
      this.hideTooltip();
      layer.clearLayers();
      let selectedShown = false;
      for (const feature of index.getClusters(bbox, zoom)) {
        const [lon, lat] = feature.geometry.coordinates;
        // Place markers on the world copy that's in view
        const position = L.latLng(lat, lon + 360 * Math.round((center - lon) / 360));
        const props = feature.properties as Partial<ClusterProps & PointProps> & { cluster?: boolean };

        if (props.cluster) {
          const clusterId = (feature.properties as any).cluster_id as number;
          const cluster = props as ClusterProps;
          const marker = L.marker(position, { icon: this.clusterIcon(cluster), riseOnHover: true });
          marker.on('click', () => {
            this.hideTooltip();
            map.setView(position, Math.min(index.getClusterExpansionZoom(clusterId), map.getMaxZoom()));
          });
          this.addTooltip(
            marker,
            this.clusterSize(cluster.count) / 2,
            () => this.clusterTooltip(cluster),
            this.clusterTitle(cluster.count, this.parameter.categorical ? 'mostCommon' : 'average')
          );
          layer.addLayer(marker);
        } else {
          const point = this.h.points[props.index!];
          if (point.station.id === this.selected) selectedShown = true;
          layer.addLayer(this.stationMarker(point, position));
        }
      }

      // Selected in a cluster (e.g. from the station list): on top of it
      if (this.selected && !selectedShown) {
        const point = this.h.points.find(({ station }) => station.id === this.selected);
        if (point) {
          const { lat, lon } = point.station;
          layer.addLayer(this.stationMarker(point, L.latLng(lat, lon + 360 * Math.round((center - lon) / 360))));
        }
      }

      // Its value may have changed (other time step)
      this.drawHighlight();
    },

    /** The highlighted station above all markers (also if it's in a cluster); hover goes to the ones below */
    drawHighlight() {
      const { map, leaflet: L } = this.h;
      this.h.highlight?.remove();
      this.h.highlight = null;
      if (!map || !L || !this.highlighted) return;
      const point = this.h.points.find(({ station }) => station.id === this.highlighted);
      if (!point) return;
      const { lat, lon } = point.station;
      const center = map.getCenter().lng;
      this.h.highlight = L.marker([lat, lon + 360 * Math.round((center - lon) / 360)], {
        // Same marker, with a ring around it
        icon: this.stationIcon(point, true),
        interactive: false,
        keyboard: false,
        zIndexOffset: 3000
      }).addTo(map);
    },

    stationMarker(point: MapPoint, position: import('leaflet').LatLng): import('leaflet').Marker {
      const L = this.h.leaflet!;
      const station = point.station;
      const marker = L.marker(position, {
        icon: this.stationIcon(point),
        riseOnHover: true,
        zIndexOffset: station.id === this.selected ? 1000 : 0
      });
      marker.on('click', () => {
        this.hideTooltip();
        this.$emit('select', station);
      });
      this.addTooltip(marker, STATION_HEIGHT / 2, () => this.stationTooltip(point), station.name);
      return marker;
    },

    clusterIcon({ sum, count, groups }: ClusterProps) {
      let color: string;
      let label: string;
      if (this.parameter.categorical) {
        // Most common group; ties go to the more severe one (later in CONDITION_GROUPS)
        const group = CONDITION_GROUPS.reduce((best, item) =>
          (groups[item.id] ?? 0) >= (groups[best.id] ?? 0) ? item : best
        );
        color = group.color;
        label = `<i class="wi wi-${group.icon}"></i>`;
      } else {
        const mean = sum / count;
        color = colorOf(this.parameter, mean);
        label = this.format(mean);
      }
      const size = this.clusterSize(count);
      // Long labels (e.g. "-12.3") in a smaller font, to fit the circle
      const long = label.length > 4 ? ' is-long' : '';
      return this.h.leaflet!.divIcon({
        className: 'map-marker',
        iconSize: [0, 0],
        html:
          `<div class="map-cluster${long}" style="--marker-bg:${color};--marker-fg:${textColorOn(color)};` +
          `--marker-size:${size}px"><span>${label}</span></div>`
      });
    },

    /** Pin at the `marker` location, above the stations; clicks go to the markers below */
    drawPin() {
      const { map, leaflet: L } = this.h;
      if (!map || !L) return;
      this.h.pin?.remove();
      this.h.pin = null;
      if (!this.marker) return;
      this.h.pin = L.marker([this.marker.lat, this.marker.lon], {
        icon: L.divIcon({
          className: 'map-pin',
          // Tip at the location
          iconSize: [26, 34],
          iconAnchor: [13, 34],
          html:
            '<svg viewBox="0 0 26 34" aria-hidden="true">' +
            '<path d="M13 1C6.4 1 1 6.3 1 12.9 1 21.6 13 33 13 33s12-11.4 12-20.1C25 6.3 19.6 1 13 1Z"/>' +
            '<circle cx="13" cy="13" r="4.5"/></svg>'
        }),
        interactive: false,
        keyboard: false,
        zIndexOffset: 5000
      }).addTo(map);
    },

    /** Label of a value without unit, with the decimals of the station details if `decimals` */
    format(value: number): string {
      const digits = this.decimals ? this.parameter.detailDigits?.[this.units] : undefined;
      return formatValue(this.parameter, value, this.units, this.locale, digits);
    },

    /** Diameter of a cluster marker: 34px for two stations, up to 50px for thousands */
    clusterSize(count: number): number {
      return Math.round(Math.min(50, 30 + Math.log2(count) * 2));
    },

    /**
     * Show the shared tooltip while the pointer is over the marker or it has keyboard focus
     * @param radius  Half the marker height: the tooltip opens above it
     * @param content HTML of the tooltip (built when it opens)
     * @param label   Accessible name of the marker (the tooltip is visual only)
     */
    addTooltip(marker: import('leaflet').Marker, radius: number, content: () => string, label: string) {
      const show = () => {
        const { map, tooltip, leaflet: L } = this.h;
        if (!map || !tooltip || !L) return;
        this.h.hovered = marker;
        tooltip.options.offset = L.point(0, -radius - 2);
        tooltip.setLatLng(marker.getLatLng()).setContent(content()).openOn(map);
      };
      const hide = () => {
        if (this.h.hovered === marker) this.hideTooltip();
      };
      marker.on('mouseover', () => {
        // Taps on touch screens emulate mouseover: the station panel shows the details there
        if (canHover()) show();
      });
      marker.on('mouseout', hide);
      marker.on('add', () => {
        const element = marker.getElement();
        if (!element) return;
        element.setAttribute('role', 'button');
        element.setAttribute('aria-label', label);
        element.addEventListener('focus', show);
        element.addEventListener('blur', hide);
      });
    },

    hideTooltip() {
      const { map, tooltip } = this.h;
      this.h.hovered = null;
      if (map && tooltip) map.closeTooltip(tooltip);
    },

    /** Value with unit, e.g. "12 °C", or the weather condition */
    valueHtml(value: number): string {
      const color = colorOf(this.parameter, value);
      if (this.parameter.categorical) {
        return (
          `<span class="map-tip-swatch" style="background:${color}"></span>` +
          `<span class="map-tip-value">${esc(this.conditionName(Math.round(value)))}</span>`
        );
      }
      const unit = this.parameter.unit[this.units];
      return (
        `<span class="map-tip-swatch" style="background:${color}"></span>` +
        `<span class="map-tip-value">${this.format(value)}` +
        (unit ? ` <small>${esc(unit)}</small>` : '') +
        '</span>'
      );
    },

    stationTooltip({ station, value }: MapPoint): string {
      return (
        `<div class="map-tip-head"><img src="${flagUrl(station.country)}" alt="" width="16" height="12">` +
        `<strong>${esc(station.name)}</strong></div>` +
        `<div class="map-tip-row">${this.valueHtml(value)}</div>`
      );
    },

    clusterTooltip({ sum, count, groups }: ClusterProps): string {
      let value: string;
      if (this.parameter.categorical) {
        // Same group as the cluster icon
        const group = CONDITION_GROUPS.reduce((best, item) =>
          (groups[item.id] ?? 0) >= (groups[best.id] ?? 0) ? item : best
        );
        value =
          `<span class="map-tip-swatch" style="background:${group.color}"></span>` +
          `<span class="map-tip-value">${esc(this.groupName(group.id))}</span>`;
      } else {
        value = this.valueHtml(sum / count);
      }
      const title = this.clusterTitle(count, this.parameter.categorical ? 'mostCommon' : 'average');
      return `<div class="map-tip-row">${value}</div><div class="map-tip-note">${esc(title)}</div>`;
    },

    stationIcon({ station, value, wdir }: MapPoint, highlighted = false) {
      const color = colorOf(this.parameter, value);
      const text = textColorOn(color);
      const label = this.parameter.categorical ? `<i class="wi wi-${conditionIcon(value)}"></i>` : this.format(value);
      // Arrow points where the wind blows to (wdir is where it comes from)
      const arrow =
        this.parameter.direction && wdir !== undefined && value > 0
          ? `<svg class="map-arrow" viewBox="0 0 10 10" style="transform:rotate(${(wdir + 180) % 360}deg)">` +
            `<path d="M5 0.5 L8.5 9 L5 7 L1.5 9 Z" fill="currentColor"/></svg>`
          : '';
      const selected = (station.id === this.selected ? ' is-selected' : '') + (highlighted ? ' is-highlighted' : '');
      return this.h.leaflet!.divIcon({
        className: 'map-marker',
        iconSize: [0, 0],
        html:
          `<div class="map-station${selected}" style="--marker-bg:${color};--marker-fg:${text}">` +
          `${arrow}<span>${label}</span></div>`
      });
    },

    /** Center a station (e.g. after selecting it from a list) */
    focus(lat: number, lon: number, zoom = 9) {
      this.h.map?.setView([lat, lon], Math.max(zoom, this.h.map.getZoom()));
    },

    /** Visible area, without the part a panel covers on the right */
    emitBounds() {
      const map = this.h.map;
      if (!map) return;
      const bounds = map.getBounds();
      const width = map.getSize().x;
      const inset = this.insetRight > 0 && this.insetRight < width ? this.insetRight : 0;
      const value: MapBounds = {
        south: bounds.getSouth(),
        west: bounds.getWest(),
        north: bounds.getNorth(),
        east: inset ? map.containerPointToLatLng([width - inset, 0]).lng : bounds.getEast()
      };
      this.$emit('bounds', value);
    },

    currentView(): MapView | null {
      const map = this.h.map;
      if (!map) return null;
      const center = map.getCenter();
      return { lat: center.lat, lon: wrapLon(center.lng), zoom: map.getZoom() };
    },

    invalidateSize() {
      this.h.map?.invalidateSize();
    },

    /**
     * PNG image of the current view: base map, overlays and markers, without the controls and
     * tooltips (every tile server sends CORS headers, so the tiles can be embedded), with
     * a half-transparent bar over its bottom: parameter, time, color scale, logo and attribution
     */
    async snapshot(caption: MapCaption): Promise<Blob> {
      const element = this.$refs.map as HTMLElement | undefined;
      if (!element || !this.h.map) throw new Error('The map is not ready');
      const scale = Math.min(window.devicePixelRatio || 1, 2);
      const [{ domToCanvas }, logo] = await Promise.all([import('modern-screenshot'), loadImage(LOGO_URL)]);
      const canvas = await domToCanvas(element, {
        scale,
        backgroundColor: '#e8eef3',
        filter: (node) =>
          !(node instanceof Element) ||
          !node.matches(
            '.leaflet-control-zoom, .leaflet-control-attribution, .leaflet-tooltip-pane, .leaflet-popup-pane'
          )
      });
      // In the bar instead (plain text: no links in an image)
      const attribution = (element.querySelector('.leaflet-control-attribution')?.textContent ?? '')
        .replace(/\s+/g, ' ')
        .trim();
      const image = addCaption(canvas, caption, attribution, logo, scale, getComputedStyle(element).fontFamily);
      const blob = await new Promise<Blob | null>((resolve) => image.toBlob(resolve, 'image/png'));
      if (!blob) throw new Error('The map could not be rendered');
      return blob;
    }
  }
});
</script>

<style lang="scss" scoped>
.station-map {
  width: 100%;
  height: 100%;
  background: #e8eef3;
}
</style>

<style lang="scss">
/* Leaflet creates the markers outside of Vue: global, prefixed styles */
.map-marker {
  // Zero-size anchor at the coordinates; the content is centered on it
  .map-cluster,
  .map-station {
    position: absolute;
    top: 0;
    left: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    transform: translate(-50%, -50%);
    background: var(--marker-bg);
    color: var(--marker-fg);
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    line-height: 1;
    white-space: nowrap;
    cursor: pointer;
    transition: transform 0.12s ease;
  }

  .map-cluster {
    width: var(--marker-size);
    height: var(--marker-size);
    border: 2px solid rgba(255, 255, 255, 0.95);
    border-radius: 50%;
    // Halo in the cluster's color: tells clusters and single stations apart
    box-shadow:
      0 0 0 4px color-mix(in srgb, var(--marker-bg) 35%, transparent),
      0 2px 6px rgba(15, 27, 45, 0.25);
    font-size: 0.8rem;

    &.is-long {
      font-size: 0.68rem;
    }

    &:hover {
      transform: translate(-50%, -50%) scale(1.08);
    }
  }

  .map-station {
    gap: 2px;
    min-width: 30px;
    height: 22px;
    padding: 0 6px;
    border: 1px solid rgba(255, 255, 255, 0.95);
    border-radius: 6px;
    box-shadow: 0 1px 4px rgba(15, 27, 45, 0.3);
    font-size: 0.72rem;

    &:hover {
      transform: translate(-50%, -50%) scale(1.12);
    }

    &.is-selected {
      border-color: var(--ms-ink, #0f1b2d);
      box-shadow:
        0 0 0 2px #fff,
        0 0 0 4px var(--ms-ink, #0f1b2d);
      transform: translate(-50%, -50%) scale(1.15);
    }

    // Hovered in the station list: larger, with a pulsing ring
    &.is-highlighted {
      border-color: #fff;
      box-shadow:
        0 0 0 2px var(--ms-primary, #0678be),
        0 4px 12px rgba(15, 27, 45, 0.4);
      transform: translate(-50%, -50%) scale(1.3);

      &::after {
        content: '';
        position: absolute;
        inset: -6px;
        border: 2px solid var(--ms-primary, #0678be);
        border-radius: 9px;
        animation: map-highlight 1.2s ease-out infinite;
        pointer-events: none;
      }

      @media (prefers-reduced-motion: reduce) {
        &::after {
          animation: none;
        }
      }
    }
  }

  @keyframes map-highlight {
    from {
      opacity: 0.9;
      transform: scale(1);
    }

    to {
      opacity: 0;
      transform: scale(1.6);
    }
  }

  // Weather condition icons
  .wi {
    font-size: 0.95em;
  }

  .map-cluster .wi {
    font-size: 1.05rem;
  }

  .map-arrow {
    width: 9px;
    height: 9px;
    flex-shrink: 0;
  }
}

/* Highlighted location (marker prop) */
.map-pin svg {
  display: block;
  width: 26px;
  height: 34px;
  filter: drop-shadow(0 2px 3px rgba(15, 27, 45, 0.35));

  path {
    fill: var(--ms-primary, #0678be);
    stroke: #fff;
    stroke-width: 1.5;
  }

  circle {
    fill: #fff;
  }
}

/* Tooltip of the hovered marker (Leaflet tooltip, restyled) */
.leaflet-tooltip.map-tip {
  padding: 0.45rem 0.65rem;
  border: 1px solid var(--ms-border, #dee2e6);
  border-radius: 10px;
  background: #fff;
  box-shadow:
    0 10px 24px -6px rgba(15, 27, 45, 0.22),
    0 2px 6px -2px rgba(15, 27, 45, 0.12);
  color: var(--ms-ink, #0f1b2d);
  font-family: inherit;
  font-size: 0.8rem;
  line-height: 1.25;
  white-space: nowrap;
  // Never in the way of the marker below it
  pointer-events: none;

  // Pointer to the marker
  &.leaflet-tooltip-top::before {
    border-top-color: #fff;
    filter: drop-shadow(0 1px 0 var(--ms-border, #dee2e6));
  }

  .map-tip-head {
    display: flex;
    align-items: center;
    gap: 0.4rem;
    max-width: 260px;
    margin-bottom: 0.25rem;

    img {
      flex-shrink: 0;
      border-radius: 2px;
      box-shadow: 0 0 0 1px rgb(0 0 0 / 8%);
      object-fit: cover;
    }

    strong {
      overflow: hidden;
      font-weight: 600;
      text-overflow: ellipsis;
    }
  }

  .map-tip-row {
    display: flex;
    align-items: center;
    gap: 0.4rem;
  }

  .map-tip-swatch {
    flex-shrink: 0;
    width: 10px;
    height: 10px;
    border-radius: 3px;
    box-shadow: inset 0 0 0 1px rgb(0 0 0 / 12%);
  }

  .map-tip-value {
    font-size: 0.95rem;
    font-variant-numeric: tabular-nums;
    font-weight: 600;

    small {
      color: var(--ms-muted, #5b6b7f);
      font-size: 0.75rem;
      font-weight: 500;
    }
  }

  .map-tip-note {
    margin-top: 0.15rem;
    color: var(--ms-muted, #5b6b7f);
    font-size: 0.72rem;
  }
}

// Keyboard focus (Leaflet makes markers focusable)
.leaflet-marker-icon.map-marker:focus-visible {
  outline: none;

  .map-cluster,
  .map-station {
    outline: 2px solid var(--ms-primary, #0678be);
    outline-offset: 2px;
  }
}
</style>
