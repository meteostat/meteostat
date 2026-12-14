import { fileURLToPath, URL } from 'node:url';
import { defineConfig } from 'vite';
import Vue from '@vitejs/plugin-vue';
import VueI18n from '@intlify/unplugin-vue-i18n/vite';
import content from './plugins/content/index.ts';

const src = fileURLToPath(new URL('./src', import.meta.url));

export default defineConfig(({ isSsrBuild }) => ({
  resolve: {
    alias: {
      '~/': `${src}/`,
      '@content/': `${fileURLToPath(new URL('./plugins/content', import.meta.url))}/`
    }
  },

  plugins: [
    // Docs: Markdown compiled at build time
    content(),
    Vue(),
    VueI18n({
      include: [`${src}/i18n/translations/**`],
      // Components use <i18n> custom blocks with inline JSON
      defaultSFCLang: 'json',
      // Translations contain HTML (e.g. links in help texts)
      strictMessage: false,
      escapeHtml: false
    })
  ],

  define: {
    // HYDRATION_DEBUG=1 npm run build: log hydration mismatches of pre-rendered pages in production builds
    __VUE_PROD_HYDRATION_MISMATCH_DETAILS__: JSON.stringify(process.env.HYDRATION_DEBUG === '1')
  },

  ssr: {
    // One FontAwesome instance for the icon library and the component (dual-package hazard otherwise)
    noExternal: [/^@fortawesome\//]
  },

  build: {
    // Lets scripts/ssg.ts add the CSS/JS a pre-rendered page needs (client build only)
    ssrManifest: !isSsrBuild
  },

  css: {
    preprocessorOptions: {
      scss: {
        // Bootstrap 5.3 still uses @import and global color functions internally
        silenceDeprecations: ['import', 'global-builtin', 'color-functions', 'if-function']
      }
    }
  }
}));
