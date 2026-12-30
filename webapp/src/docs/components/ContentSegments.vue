<template>
  <template v-for="(segment, i) in segments" :key="i">
    <div v-if="'html' in segment" class="segment" v-html="segment.html" />
    <ContentTabs v-else-if="segment.widget === 'tabs'" :tabs="segment.props.tabs">
      <template v-for="(children, t) in segment.children ?? []" :key="t" #[`tab-${t}`]>
        <ContentSegments :segments="children" />
      </template>
    </ContentTabs>
    <component :is="widgets[segment.widget]" v-else v-bind="segment.props" />
  </template>
</template>

<script setup lang="ts">
import { defineAsyncComponent } from 'vue';
import type { Segment, WidgetName } from '@content/types.ts';
import ContentTabs from '../widgets/ContentTabs.vue';

defineProps<{ segments: Segment[] }>();

// Heavier widgets are loaded only on the pages that use them
const widgets: Record<Exclude<WidgetName, 'tabs'>, any> = {
  'parameters-table': defineAsyncComponent(() => import('../widgets/ParametersTable.vue')),
  'providers-table': defineAsyncComponent(() => import('../widgets/ProvidersTable.vue')),
  mermaid: defineAsyncComponent(() => import('../widgets/MermaidDiagram.vue')),
  chart: defineAsyncComponent(() => import('../widgets/ChartWidget.vue'))
};
</script>

<style>
/* Segments are layout-neutral wrappers around static HTML */
.segment {
  display: contents;
}
</style>
