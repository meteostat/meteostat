interface Window {
  /** Matomo command queue (index.html) */
  _paq?: unknown[][];
  /** The ad script could not be loaded (index.html), usually because of an ad blocker */
  adsBlocked?: boolean;
  /** Google's consent management platform (src/utils/consent.ts) */
  googlefc?: {
    callbackQueue?: Array<Record<string, () => void> | (() => void)>;
    showRevocationMessage?: () => void;
  };
  /** IAB TCF v2 API, provided by Google's consent management platform */
  __tcfapi?: (command: string, version: number, callback: (...args: any[]) => void, parameter?: unknown) => void;
}

interface ImportMetaEnv {
  readonly VITE_CARTO_API_KEY?: string;
  /** Base URL of the Meteostat API (default https://api.meteostat.net), e.g. http://localhost:8080 */
  readonly VITE_API?: string;
  /** Reference period of the monthly anomalies on the maps: first and last year (default 1991–2020) */
  readonly VITE_REFERENCE_PERIOD_START?: string;
  readonly VITE_REFERENCE_PERIOD_END?: string;
}

declare module 'virtual:content/docs' {
  const manifest: import('../plugins/content/types.ts').DocsManifest;
  export default manifest;
}

declare module '*.md' {
  const page: import('../plugins/content/types.ts').PageModule;
  export default page;
}
