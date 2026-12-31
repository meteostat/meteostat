<template>
  <span v-if="reference">
    {{ t('data') }}:
    <router-link :to="$lp(`/station/${reference.id}${tabPath(tab)}`)">{{ reference.name }}</router-link>
    ({{ format.distance(reference.distance / 1000) }})
  </span>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n';
import { tabPath, type LocationTab } from '~/seo/tabs';
import { useLocation } from './context';
import { useFormat } from './format';

/** Places: names the reference station below a visual with its data (src/utils/reference.ts) */
defineProps<{ tab: LocationTab }>();
const { t } = useI18n();
const format = useFormat();
const { reference } = useLocation();
</script>

<i18n src="./location.i18n.json" />
