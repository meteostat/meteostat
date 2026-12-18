<template>
  <div class="research-marquee">
    <span class="research-marquee-label">{{ t('usedBy') }}</span>
    <div class="marquee">
      <!-- The list twice, for a seamless loop; the copy is hidden from assistive tech -->
      <div class="marquee-track">
        <ul v-for="copy in 2" :key="copy" class="marquee-list" :aria-hidden="copy === 2 ? 'true' : undefined">
          <li v-for="institution in institutions" :key="institution.name">
            <a
              :href="`https://doi.org/${institution.doi}`"
              :tabindex="copy === 2 ? -1 : undefined"
              target="_blank"
              rel="noreferrer"
            >
              {{ institution.name }}
            </a>
          </li>
        </ul>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from 'vue';
import { useI18n } from 'vue-i18n';
import { RESEARCH_INSTITUTIONS } from '~/sponsors';

/** A thin, auto-scrolling line of institutions whose research used Meteostat data, each linked to its paper */
export default defineComponent({
  name: 'ResearchMarquee',

  setup() {
    const { t } = useI18n();
    return { t, institutions: RESEARCH_INSTITUTIONS };
  }
});
</script>

<style lang="scss" scoped>
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

.research-marquee {
  display: flex;
  gap: 1.25rem;
  align-items: center;

  @include media-breakpoint-down(md) {
    flex-direction: column;
    gap: 0.6rem;
    align-items: stretch;
  }

  &-label {
    flex: none;
    color: var(--ms-subtle);
    font-size: 0.75rem;
    font-weight: 650;
    letter-spacing: 0.08em;
    text-transform: uppercase;
  }
}

.marquee {
  overflow: hidden;
  min-width: 0;
  flex: 1;
  mask-image: linear-gradient(90deg, transparent, #000 6%, #000 94%, transparent);

  &-track {
    display: flex;
    width: max-content;
    animation: research-marquee-scroll 45s linear infinite;
  }

  &:hover &-track,
  &:focus-within &-track {
    animation-play-state: paused;
  }

  &-list {
    display: flex;
    flex: none;
    gap: 2.25rem;
    margin: 0;
    padding: 0 2.25rem 0 0;
    list-style: none;

    a {
      color: var(--ms-muted);
      font-size: 1rem;
      font-weight: 650;
      letter-spacing: -0.01em;
      white-space: nowrap;
      text-decoration: none;
      transition: color 0.15s;

      &:hover {
        color: var(--ms-ink);
      }
    }
  }
}

@keyframes research-marquee-scroll {
  to {
    transform: translateX(-50%);
  }
}

// No motion: one static, wrapping list
@media (prefers-reduced-motion: reduce) {
  .marquee {
    mask-image: none;

    &-track {
      width: auto;
      animation: none;
    }

    &-list {
      flex-wrap: wrap;
      gap: 0.4rem 1.5rem;

      &[aria-hidden='true'] {
        display: none;
      }
    }
  }
}
</style>

<i18n>
{
  "en": {
    "usedBy": "Used in research by"
  },
  "de": {
    "usedBy": "Genutzt in Studien von"
  },
  "it": {
    "usedBy": "Usato nella ricerca da"
  },
  "es": {
    "usedBy": "Usado en investigaciones de"
  },
  "nl": {
    "usedBy": "Gebruikt in onderzoek door"
  },
  "fr": {
    "usedBy": "Utilisé dans la recherche par"
  },
  "pt": {
    "usedBy": "Usado em investigação por"
  },
  "ru": {
    "usedBy": "Используется в исследованиях"
  }
}
</i18n>
