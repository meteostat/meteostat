<template>
  <!-- Fixed height, any width -->
  <div
    v-if="height"
    class="chart-box"
    :class="{ 'chart-with-legend': hasLegend }"
    :style="{ '--height': `${height}px` }"
  >
    <canvas ref="chart" role="img" :aria-label="label" />
  </div>
  <canvas v-else ref="chart" class="chart" :class="`chart-${type}`" role="img" :aria-label="label" />
</template>

<script lang="js">
import { defineComponent } from 'vue';
import DebounceMixin from '../Debounce.mixin.ts';
import BandsPlugin from './Bands.plugin.ts';
import IconRowPlugin from './IconRow.plugin.ts';

// Space between the legend (top) and the plot area
const LegendSpacingPlugin = {
  id: 'legendSpacing',
  beforeInit(chart) {
    const legend = chart.legend;
    if (!legend || legend._spaced || chart.options.plugins.legend?.display === false) return;
    const fit = legend.fit;
    legend.fit = function () {
      fit.call(this);
      this.height += 14;
    };
    legend._spaced = true;
  }
};

export default defineComponent({
  name: 'Chart',

  mixins: [DebounceMixin],

  props: {
    type: {
      type: String,
      required: true
    },
    data: {
      type: Object,
      required: true
    },
    options: {
      type: Object,
      default: () => {
        return {};
      }
    },
    /** Height in pixels, a bit more on large screens (default: depends on the width) */
    height: {
      type: Number,
      default: null
    },
    /** What the chart shows, for screen readers */
    label: {
      type: String,
      default: null
    }
  },

  data() {
    return {
      loading: false,
      instance: null
    };
  },

  computed: {
    hasLegend() {
      return this.options.plugins?.legend?.display !== false;
    }
  },

  watch: {
    async data() {
      if (!this.loading) {
        await this.createChart();
      }
    }
  },

  async mounted() {
    this.applyTheme();
    // Register plugins
    this.$chart.register(LegendSpacingPlugin);
    this.$chart.register(BandsPlugin);
    this.$chart.register(IconRowPlugin);
    // Create chart
    await this.createChart();
    // Update on resize
    window.addEventListener('resize', this.onResize);
  },

  beforeUnmount() {
    window.removeEventListener('resize', this.onResize);
    this.instance?.destroy();
    this.instance = null;
  },

  methods: {
    /** Chart.js defaults matching the app's design tokens (src/style/tokens.scss) */
    applyTheme() {
      const d = this.$chart.defaults;
      d.font.family = getComputedStyle(document.body).fontFamily;
      d.font.size = 12;
      d.color = '#8693a5';
      d.borderColor = '#e9edf3';
      // Legend: small dots above the chart, right-aligned
      d.plugins.legend.position = 'top';
      d.plugins.legend.align = 'end';
      d.plugins.legend.labels.usePointStyle = true;
      d.plugins.legend.labels.pointStyle = 'circle';
      d.plugins.legend.labels.boxWidth = 7;
      d.plugins.legend.labels.boxHeight = 7;
      d.plugins.legend.labels.padding = 14;
      d.plugins.legend.labels.color = '#5d6b7e';
      d.plugins.legend.labels.font = { size: 12, weight: 500 };
      // Tooltip: dark card
      Object.assign(d.plugins.tooltip, {
        backgroundColor: 'rgba(15, 27, 45, 0.92)',
        titleColor: '#fff',
        bodyColor: 'rgba(255, 255, 255, 0.85)',
        titleFont: { weight: 600, size: 12 },
        bodyFont: { size: 12 },
        padding: 10,
        cornerRadius: 8,
        boxPadding: 4,
        usePointStyle: true
      });
    },
    async createChart() {
      // Start loading
      this.loading = true;
      // Mobile device?
      const isMobile = window.matchMedia('(max-width: 768px)').matches;
      // Numbers in the language of the page, not of the browser
      this.$chart.defaults.locale = document.documentElement.lang || undefined;
      // Chart defaults
      this.$chart.defaults.aspectRatio = isMobile ? 1.5 : 2;
      this.$chart.defaults.scale.title.display = isMobile ? false : true;
      // Get canvas
      let ctx = this.$refs.chart;
      // Chart options
      const options = {
        animation: false,
        maintainAspectRatio: !this.height,
        ...this.options
      };
      // Destroy chart if exists
      if (this.instance) {
        await this.instance.destroy();
      }
      // Create chart
      this.instance = new this.$chart(ctx, {
        type: this.type,
        data: this.data,
        options
      });
      // Finish loading
      this.loading = false;
    },
    onResize() {
      // Charts with a fixed height follow their box by themselves
      if (this.height) return;
      this.debounce(this.createChart, 500, `chart-${this.instance?.id}`);
    }
  }
});
</script>

<style lang="scss" scoped>
.chart {
  width: 100%;
  max-height: 428px;
}

.chart-box {
  position: relative;
  width: 100%;
  height: var(--height);

  // Wide charts would look flat
  @media (min-width: 992px) {
    height: calc(1.25 * var(--height));
  }
}
</style>
