import { safeDecode } from './url';
import type { RouterScrollBehavior } from 'vue-router';

/** Space kept free above anchor targets (sticky docs bar) */
export const SCROLL_OFFSET = 88;

/** Fired by docs pages once their Markdown chunk has rendered */
export const CONTENT_READY = 'content:ready';

const contentReady = () =>
  new Promise<void>((resolve) => {
    const done = () => {
      window.removeEventListener(CONTENT_READY, done);
      resolve();
    };
    window.addEventListener(CONTENT_READY, done);
    setTimeout(done, 2000);
  });

/**
 * Router scroll behaviour: back/forward restores the position, #anchors scroll to
 * the heading (waiting for lazily loaded content), new pages start at the top.
 */
export const scrollBehavior: RouterScrollBehavior = async (to, from, saved) => {
  if (to.path !== from.path && /^\/docs(\/|$)/.test(to.path) && (saved || to.hash)) await contentReady();
  if (saved) return saved;
  if (to.hash) {
    const el = document.getElementById(safeDecode(to.hash.slice(1)));
    if (el) return { el, top: SCROLL_OFFSET, behavior: to.path === from.path ? 'smooth' : 'auto' };
  }
  // Only the query changed (date range, period, filters): stay where the control is
  if (to.path === from.path) return false;
  return { top: 0 };
};
