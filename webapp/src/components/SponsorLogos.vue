<template>
  <div class="sponsor-logos">
    <component
      :is="sponsor.url ? 'a' : 'span'"
      v-for="sponsor in sponsors"
      :key="sponsor.id"
      :href="sponsor.url"
      :target="sponsor.url ? '_blank' : undefined"
      :rel="sponsor.url ? 'noreferrer sponsored' : undefined"
      class="sponsor-logo"
      :title="sponsor.name"
    >
      <img
        v-if="sponsorLogo(sponsor)"
        :src="sponsorLogo(sponsor)"
        :alt="sponsor.name"
        :height="size"
        :style="{ height: `${size}px` }"
        loading="lazy"
      />
      <span v-else class="sponsor-logo-name" :style="{ fontSize: `${Math.max(13, Math.round(size * 0.75))}px` }">{{
        sponsor.name
      }}</span>
    </component>
  </div>
</template>

<script lang="ts">
import { defineComponent, type PropType } from 'vue';
import { sponsorLogo, type Sponsor } from '~/sponsors';

/** Logos of sponsors, or their names as a wordmark without one, each linked to the sponsor */
export default defineComponent({
  name: 'SponsorLogos',

  props: {
    sponsors: { type: Array as PropType<Sponsor[]>, required: true },
    /** Logo height in px */
    size: { type: Number, default: 48 }
  },

  setup() {
    return { sponsorLogo };
  }
});
</script>

<style lang="scss" scoped>
.sponsor-logos {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 1rem 1.5rem;
}

.sponsor-logo {
  display: inline-flex;
  align-items: center;
  color: inherit;
  text-decoration: none;

  img {
    width: auto;
    max-width: 240px;
    border-radius: 0.5rem;
    object-fit: contain;
  }
}

.sponsor-logo-name {
  color: var(--ms-ink);
  font-weight: 700;
  letter-spacing: -0.02em;
  line-height: 1.1;
  white-space: nowrap;
}
</style>
