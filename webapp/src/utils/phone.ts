import { onBeforeUnmount, onMounted, ref, type Ref } from 'vue';

/** Phones, as in the styles (below Bootstrap's `md`). False until the page is mounted, like on the server */
export function usePhone(): Ref<boolean> {
  const phone = ref(false);
  let query: MediaQueryList | undefined;
  const update = () => (phone.value = query!.matches);
  onMounted(() => {
    query = window.matchMedia('(max-width: 767.98px)');
    update();
    query.addEventListener('change', update);
  });
  onBeforeUnmount(() => query?.removeEventListener('change', update));
  return phone;
}
