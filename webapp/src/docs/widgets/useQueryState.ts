import { computed, onMounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';

/**
 * A string ref backed by a URL query parameter (replaceState, keeps other params and the hash).
 * Pre-rendered pages have no query, so the value is the fallback until the component is mounted.
 */
export function useQueryState(key: string, fallback: string) {
  const route = useRoute();
  const router = useRouter();
  const mounted = ref(false);
  onMounted(() => (mounted.value = true));
  return computed<string>({
    get: () => {
      if (!mounted.value) return fallback;
      const value = route.query[key];
      return typeof value === 'string' && value !== '' ? value : fallback;
    },
    set: (value) => {
      const query = { ...route.query };
      if (value && value !== fallback) query[key] = value;
      else delete query[key];
      router.replace({ query, hash: route.hash });
    }
  });
}
