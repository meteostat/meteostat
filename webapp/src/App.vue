<template>
  <div class="d-flex flex-column h-100">
    <!-- Loading: thin progress bar at the top, never blocks the page -->
    <div class="loading-bar" aria-hidden="true" />

    <!-- Navbar -->
    <Navbar />

    <!-- Router View -->
    <main class="flex-shrink-0">
      <router-view :key="viewKey" />
    </main>

    <!-- Footer -->
    <Footer />
  </div>
</template>

<script lang="ts">
import { defineComponent } from 'vue';
import { useI18n } from 'vue-i18n';
import { useHead } from '@unhead/vue';
import { useSettingsStore } from '~/stores/settings';
import { appTitle, appDescription } from '~/seo/meta';
import Navbar from './components/Navbar.vue';
import Footer from './components/Footer.vue';

export default defineComponent({
  name: 'App',

  components: {
    Navbar,
    Footer
  },

  setup(): Record<string, any> {
    const { t, locale } = useI18n();
    const settings = useSettingsStore();

    // Persist settings app-wide. Components that change settings may be unmounted
    // in the same tick, so their own watchers can't be relied on.
    settings.$subscribe((_mutation, state) => {
      window.localStorage.setItem('settings', JSON.stringify(state));
    });

    useHead({
      title: appTitle(locale.value),
      meta: [
        {
          name: 'description',
          content: appDescription(locale.value)
        }
      ],
      htmlAttrs: {
        lang: locale
      }
    });

    return { t, settings };
  },

  computed: {
    /** Views which stay mounted between pages: the docs (sidebar, scroll position) and the tabs of a location */
    viewKey(): string {
      const { path, name, params } = this.$route;
      if (path.startsWith('/docs')) return '/docs';
      if (name === 'Station' || name === 'Place') return `/${String(name)}/${params.id}`;
      return path;
    }
  },

  mounted() {
    this.$nextTick(() => {
      document.body.removeAttribute('style');
      this.$loaded();
    });
  }
});
</script>
