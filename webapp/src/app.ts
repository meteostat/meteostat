/**
 * App factory shared by the browser entry (main.ts) and the SSG entry (entry-server.ts).
 *
 * Everything here must be safe to run in Node: browser-only setup (Bootstrap JS, Chart.js,
 * v-calendar, analytics) stays in main.ts.
 */
import { createApp, createSSRApp, type App as VueApp, type Directive, type Plugin } from 'vue';
import { createRouter, type Router, type RouterHistory } from 'vue-router';
import { createPinia } from 'pinia';
import { library, config as fontAwesomeConfig } from '@fortawesome/fontawesome-svg-core';
// Ship FontAwesome's CSS with the bundle instead of injecting it at runtime, so pre-rendered
// pages show correctly sized icons before (and without) JavaScript
import '@fortawesome/fontawesome-svg-core/styles.css';
import {
  faSearch,
  faEllipsisV,
  faCog,
  faCalendarAlt,
  faArrowUp,
  faArrowDown,
  faArrowRight,
  faExclamationCircle,
  faRedo,
  faPlay,
  faBackward,
  faForward,
  faExpand,
  faPause,
  faHeart,
  faUserFriends,
  faHandHoldingUsd,
  faCode,
  faCommentAlt,
  faMapMarkerAlt,
  faTrash,
  faDownload,
  faCircle,
  faQuestionCircle,
  faTable,
  faChartLine,
  faCopy,
  faCheck,
  faPlus,
  faCrosshairs,
  faCompress,
  faCircleInfo,
  faChevronDown,
  faTemperatureHalf,
  faTemperatureLow,
  faTemperatureHigh,
  faTemperatureArrowDown,
  faTemperatureArrowUp,
  faDroplet,
  faCloudRain,
  faSnowflake,
  faWind,
  faGaugeHigh,
  faCloud,
  faBackwardStep,
  faForwardStep,
  faChevronLeft,
  faChevronRight,
  faChevronUp,
  faTowerBroadcast,
  faClock,
  faCalendarDay,
  faCalendarDays,
  faCloudBolt,
  faSun,
  faSliders,
  faList,
  faMountain,
  faGlobe,
  faSignal,
  faClockRotateLeft
} from '@fortawesome/free-solid-svg-icons';
import {
  faPatreon,
  faPaypal,
  faGithub,
  faLinkedin,
  faLinkedinIn,
  faFacebookF
} from '@fortawesome/free-brands-svg-icons';
import { FontAwesomeIcon } from '@fortawesome/vue-fontawesome';
import routes from './router';
import { installI18n } from './i18n';
import { localePath } from './i18n/path';
import { API } from './utils/meteostat';
import { scrollBehavior } from './utils/scroll';
import App from './App.vue';

fontAwesomeConfig.autoAddCss = false;

library.add(
  faGlobe,
  faSearch,
  faMountain,
  faEllipsisV,
  faCog,
  faCalendarAlt,
  faArrowUp,
  faArrowDown,
  faExclamationCircle,
  faRedo,
  faPlay,
  faBackward,
  faForward,
  faExpand,
  faPause,
  faHeart,
  faUserFriends,
  faHandHoldingUsd,
  faCode,
  faCommentAlt,
  faMapMarkerAlt,
  faTrash,
  faDownload,
  faCircle,
  faQuestionCircle,
  faTable,
  faChartLine,
  faCopy,
  faCheck,
  faPlus,
  faCrosshairs,
  faCompress,
  faCircleInfo,
  faChevronDown,
  faTemperatureHalf,
  faTemperatureLow,
  faTemperatureHigh,
  faTemperatureArrowDown,
  faTemperatureArrowUp,
  faDroplet,
  faCloudRain,
  faSnowflake,
  faWind,
  faGaugeHigh,
  faCloud,
  faBackwardStep,
  faForwardStep,
  faChevronLeft,
  faChevronRight,
  faChevronUp,
  faTowerBroadcast,
  faClock,
  faCalendarDay,
  faCalendarDays,
  faCloudBolt,
  faSun,
  faSliders,
  faList,
  faPatreon,
  faPaypal,
  faGithub,
  faLinkedin,
  faLinkedinIn,
  faFacebookF,
  faArrowRight,
  faSignal,
  faClockRotateLeft
);

declare module 'vue' {
  export interface ComponentCustomProperties {
    $loading(uid: string): any;
    $loaded(uid?: string): any;
    $bs: any;
    $chart: any;
    $api: string;
    $locale: string;
    /** Locale-aware app path: $lp('/sponsor') → /de/sponsor */
    $lp: typeof localePath;
    $state: { loading: string[] };
  }
}

export interface AppOptions {
  locale: string;
  history: RouterHistory;
  head: Plugin;
  /** Create an app that hydrates server-rendered (SSG) markup */
  hydrate?: boolean;
}

/** Bootstrap tooltips (browser only; renders nothing on the server) */
function tooltipDirective(app: VueApp): Directive<HTMLElement, any> {
  const attach = (el: HTMLElement, binding: { value: any }) => {
    const Tooltip = app.config.globalProperties.$bs?.Tooltip?.default;
    if (
      !Tooltip ||
      window.matchMedia('(hover: none)').matches ||
      !binding?.value ||
      (typeof binding.value !== 'string' && typeof binding.value?.title !== 'string')
    ) {
      return;
    }
    if (!Tooltip.getInstance(el)) {
      new Tooltip(el, typeof binding.value === 'object' ? binding.value : { title: binding.value });
    }
  };
  return { mounted: attach, updated: attach, getSSRProps: () => ({}) };
}

export async function createMeteostatApp({ locale, history, head, hydrate = false }: AppOptions): Promise<{
  app: VueApp;
  router: Router;
}> {
  const app = hydrate || import.meta.env.SSR ? createSSRApp(App) : createApp(App);
  const router = createRouter({ history, routes, scrollBehavior });

  app.use(head);
  await installI18n(app, locale);

  app.config.globalProperties.$locale = locale;
  app.config.globalProperties.$lp = localePath;
  // Meteostat API (src/utils/meteostat.ts), also serves the search and places (GeoNames)
  app.config.globalProperties.$api = API;
  // Loading state: a non-blocking progress bar (App.vue) while any task is pending.
  // A task that never finishes is dropped after LOADING_LIMIT, so the bar can't stick.
  const LOADING_LIMIT = 30_000;
  const loadingTimers = new Map<string, ReturnType<typeof setTimeout>>();
  app.config.globalProperties.$state = { loading: [] };
  app.config.globalProperties.$loading = (uid: string): void => {
    const state = app.config.globalProperties.$state;
    if (!state.loading.includes(uid)) state.loading.push(uid);
    clearTimeout(loadingTimers.get(uid));
    loadingTimers.set(
      uid,
      setTimeout(() => app.config.globalProperties.$loaded(uid), LOADING_LIMIT)
    );
    document.body.classList.add('loading');
    document.body.setAttribute('aria-busy', 'true');
  };
  app.config.globalProperties.$loaded = (uid?: string): void => {
    const state = app.config.globalProperties.$state;
    if (uid) {
      state.loading = state.loading.filter((item: string): boolean => item !== uid);
      clearTimeout(loadingTimers.get(uid));
      loadingTimers.delete(uid);
    }
    if (state.loading.length === 0) {
      document.body.classList.remove('loading');
      document.body.removeAttribute('aria-busy');
    }
  };

  app.use(createPinia());
  // Existing templates use <icon>; renaming would touch every component
  // eslint-disable-next-line vue/multi-word-component-names
  app.component('Icon', FontAwesomeIcon);
  app.directive('tooltip', tooltipDirective(app));
  app.use(router);

  return { app, router };
}
