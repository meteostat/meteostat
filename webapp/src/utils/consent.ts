/**
 * Ad consent is handled by Google's consent management platform (AdSense → Privacy & messaging),
 * loaded together with adsbygoogle.js. Matomo runs cookieless and needs no consent.
 *
 * API: https://developers.google.com/funding-choices/fc-api-docs
 */

function queue(callback: Record<string, () => void> | (() => void)): void {
  window.googlefc = window.googlefc || {};
  window.googlefc.callbackQueue = window.googlefc.callbackQueue || [];
  window.googlefc.callbackQueue.push(callback);
}

/**
 * Calls back once if a consent message applies to the visitor (GDPR regions). Never calls back
 * outside these regions, or when the consent script is blocked.
 */
export function onConsentApplies(callback: () => void): void {
  queue({
    CONSENT_API_READY: () => {
      const listener = (data: { gdprApplies?: boolean; listenerId?: number } | null, success: boolean) => {
        if (!success || !data) return;
        if (data.gdprApplies) callback();
        window.__tcfapi?.('removeEventListener', 2, () => undefined, data.listenerId);
      };
      window.__tcfapi?.('addEventListener', 2, listener);
    }
  });
}

/** Show the consent message again so visitors can change their choice */
export function showConsentSettings(): void {
  queue(() => window.googlefc?.showRevocationMessage?.());
}
