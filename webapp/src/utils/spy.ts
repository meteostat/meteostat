/** Distance from the top of the viewport at which sections end up after scrolling to them */
const SCROLL_OFFSET = 78;

const isElementInViewport = (el: HTMLElement): boolean => {
  if (el) {
    const rect = el.getBoundingClientRect();

    return el.offsetParent !== null && rect.top <= (window.innerHeight || document.documentElement.clientHeight);
  }
  return true;
};

const scrollToElement = (id: string) => {
  const el = document?.getElementById(id);
  if (el) {
    const top = el.getBoundingClientRect()?.top + window?.pageYOffset - SCROLL_OFFSET;
    window?.scrollTo({
      top: top,
      behavior: 'smooth'
    });
  }
};

export { SCROLL_OFFSET, isElementInViewport, scrollToElement };
