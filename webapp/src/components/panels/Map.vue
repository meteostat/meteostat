<template>
  <div>
    <div ref="map" class="map" />
  </div>
</template>

<script lang="ts">
import useLeaflet, { TILE_URL, TILE_ATTRIBUTION, TILE_MAX_ZOOM } from '../../utils/leaflet';
import '../../../node_modules/leaflet/dist/leaflet.css';

export default {
  name: 'Map',

  data: () => ({
    remove: null as (() => void) | null
  }),

  props: {
    lat: {
      type: Number,
      required: true
    },
    lon: {
      type: Number,
      required: true
    }
  },

  async mounted(): Promise<void> {
    const L = await useLeaflet();
    // The page was left while Leaflet was loading
    const element = this.$refs.map as HTMLElement | undefined;
    if (!element) return;

    // Swiping over the map scrolls the page on phones; two fingers zoom
    const map = L.map(element, { dragging: !L.Browser.mobile }).setView([this.lat, this.lon], 9);

    this.remove = () => map.remove();

    // The scroll wheel scrolls the page
    map.scrollWheelZoom.disable();
    map.attributionControl.setPrefix(false);

    L.tileLayer(TILE_URL, {
      maxZoom: TILE_MAX_ZOOM,
      attribution: TILE_ATTRIBUTION,
      id: 'osm'
    }).addTo(map);

    L.circleMarker([this.lat, this.lon], {
      radius: 8,
      color: '#ffffff',
      weight: 1,
      fillColor: '#0678BE',
      fillOpacity: 1
    }).addTo(map);
  },

  beforeUnmount(): void {
    this.remove?.();
  }
};
</script>

<style lang="scss" scoped>
.map {
  width: 100%;
  height: 100%;
}
</style>
