<template>
  <div>
    <div ref="map" class="map rounded-top" />
  </div>
</template>

<script lang="ts">
import useLeaflet, { TILE_URL, TILE_ATTRIBUTION, TILE_MAX_ZOOM } from '../../utils/leaflet';
import '../../../node_modules/leaflet/dist/leaflet.css';

export default {
  name: 'Map',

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

    let map = L.map(this.$refs.map as HTMLElement).setView([this.lat, this.lon], 4);

    map.dragging.disable();
    map.touchZoom.disable();
    map.doubleClickZoom.disable();
    map.scrollWheelZoom.disable();
    map.boxZoom.disable();
    map.keyboard.disable();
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
  }
};
</script>

<style lang="scss" scoped>
.map {
  width: 100%;
  height: 240px;
}
</style>
