<template>
  <!-- Class names without "ad" or "sponsor", which ad blockers may hide -->
  <aside v-if="replaced" class="support-note">
    <span><icon :icon="['fas', 'heart']" /> {{ t('text') }}</span>
    <router-link class="btn btn-light btn-sm" :to="$lp('/sponsor')">{{ t('becomeSponsor') }}</router-link>
  </aside>
  <ins
    v-else
    ref="unit"
    class="adsbygoogle"
    data-ad-client="ca-pub-6830849181977374"
    :data-ad-slot="slotId"
    data-ad-format="auto"
    data-full-width-responsive="true"
  />
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue';
import { useI18n } from 'vue-i18n';

/**
 * AdSense unit. With an ad blocker, and on localhost, where there are no ads, it asks for support
 * instead. A slot which Google leaves empty stays hidden.
 */
defineProps<{ slotId: string }>();
const { t } = useI18n();

const replaced = ref(false);
const unit = ref<HTMLElement>();
const replace = () => (replaced.value = true);

/** Time for ad blockers to hide the unit */
const CHECK_DELAY = 1500;
let timer: ReturnType<typeof setTimeout> | undefined;
/** Hidden by an ad blocker which lets the script load */
function check() {
  const element = unit.value;
  if (element && element.dataset.adStatus !== 'unfilled' && getComputedStyle(element).display === 'none') replace();
}

onMounted(() => {
  if (window.adsBlocked || ['localhost', '127.0.0.1'].includes(location.hostname)) {
    replace();
    return;
  }
  window.addEventListener('adsblocked', replace);
  timer = setTimeout(check, CHECK_DELAY);
  const w = window as any;
  w.adsbygoogle = w.adsbygoogle || [];
  // Personalization follows the visitor's choice in Google's consent message
  w.adsbygoogle.push({});
});
onBeforeUnmount(() => {
  window.removeEventListener('adsblocked', replace);
  clearTimeout(timer);
});
</script>

<style lang="scss" scoped>
ins.adsbygoogle {
  display: block;

  &[data-ad-status='unfilled'] {
    display: none !important;
  }
}

.support-note {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 0.75rem;
  align-items: center;
  justify-content: center;
  padding: 0.75rem 1rem;
  border-radius: var(--ms-radius);
  background: var(--ms-surface-2);
  color: var(--ms-muted);
  font-size: 0.875rem;
  text-align: center;

  svg {
    margin-right: 0.3rem;
    color: #e0245e;
  }
}
</style>

<i18n lang="json">
{
  "en": { "text": "Meteostat is free for everyone. Help keep it that way." },
  "de": { "text": "Meteostat ist für alle kostenlos. Helfen Sie mit, dass es so bleibt." },
  "it": { "text": "Meteostat è gratuito per tutti. Aiutaci a mantenerlo così." },
  "es": { "text": "Meteostat es gratuito para todos. Ayúdanos a que siga siendo así." },
  "nl": { "text": "Meteostat is gratis voor iedereen. Help mee om dat zo te houden." },
  "fr": { "text": "Meteostat est gratuit pour tous. Aidez-nous à ce que cela reste ainsi." },
  "pt": { "text": "O Meteostat é gratuito para todos. Ajude a mantê-lo assim." },
  "ru": { "text": "Meteostat бесплатен для всех. Помогите сохранить это." }
}
</i18n>
