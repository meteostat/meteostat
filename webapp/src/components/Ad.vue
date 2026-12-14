<template>
  <ins
    class="adsbygoogle"
    data-ad-client="ca-pub-6830849181977374"
    :data-ad-slot="slotId"
    data-ad-format="auto"
    data-full-width-responsive="true"
  />
</template>

<script lang="ts">
import { defineComponent } from 'vue';

export default defineComponent({
  name: 'Ad',

  props: {
    slotId: {
      type: String,
      required: true
    }
  },

  mounted() {
    const w = window as any;
    w.adsbygoogle = w.adsbygoogle || [];
    // Personalization follows the visitor's choice in Google's consent message
    w.adsbygoogle.push({});
  }
});
</script>

<style lang="scss" scoped>
ins.adsbygoogle {
  display: block;

  &[data-ad-status='unfilled'] {
    display: none !important;
  }
}
</style>
