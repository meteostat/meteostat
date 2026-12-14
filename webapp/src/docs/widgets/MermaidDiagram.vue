<template>
  <figure class="mermaid-widget" :class="{ ready: !!svg }">
    <div v-if="svg" class="mermaid-svg" v-html="svg" />
    <div v-else class="mermaid-loading" aria-hidden="true" />
  </figure>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue';

const props = defineProps<{ code: string }>();
const svg = ref('');
let counter = 0;

onMounted(async () => {
  const { default: mermaid } = await import('mermaid');
  mermaid.initialize({
    startOnLoad: false,
    // Diagram sources are first-party; `click` links are rewritten to /docs/… at build time
    securityLevel: 'loose',
    theme: 'base',
    fontFamily: 'inherit',
    themeVariables: {
      primaryColor: '#eef6fc',
      primaryBorderColor: '#0678be',
      primaryTextColor: '#0f1b2d',
      lineColor: '#8693a5',
      fontSize: '14px'
    },
    flowchart: { curve: 'basis', padding: 18, nodeSpacing: 40, rankSpacing: 56 }
  });
  const { svg: rendered } = await mermaid.render(`mermaid-${Date.now()}-${++counter}`, props.code);
  svg.value = rendered;
});
</script>

<style lang="scss">
@import '~/style/variables';

.mermaid-widget {
  display: flex;
  justify-content: center;
  margin: 0 0 1.5rem;
  padding: 1.5rem 1rem;
  border: 1px solid var(--ms-border);
  border-radius: var(--ms-radius-lg);
  background:
    radial-gradient(circle at 1px 1px, rgba(15, 27, 45, 0.07) 1px, transparent 0) 0 0 / 18px 18px,
    #fbfcfe;

  .mermaid-svg {
    width: 100%;
    overflow-x: auto;
    text-align: center;

    svg {
      max-width: 100% !important;
      height: auto;
    }

    .node rect,
    .node path,
    .node polygon,
    .node circle {
      stroke-width: 1.5px;
      filter: drop-shadow(0 2px 4px rgba(15, 27, 45, 0.08));
    }

    .clickable {
      cursor: pointer;
    }

    // The app sets `a > * { pointer-events: none }` (default.scss). SVG <a> elements have no
    // geometry of their own, so clicks must reach their children to hit the link.
    a,
    a > * {
      pointer-events: auto;
      cursor: pointer;
    }

    .clickable:hover rect,
    .clickable:hover path,
    .clickable:hover polygon {
      fill: #dcedf9 !important;
    }

    .nodeLabel {
      line-height: 1.35;

      small {
        color: var(--ms-muted);
        font-size: 0.82em;
      }
    }

    a:hover .nodeLabel {
      color: $primary !important;
    }
  }

  .mermaid-loading {
    width: 100%;
    height: 180px;
    border-radius: var(--ms-radius);
    background: linear-gradient(90deg, var(--ms-surface) 25%, var(--ms-surface-2) 50%, var(--ms-surface) 75%) 0 0 / 200%
      100%;
    animation: shimmer 1.2s infinite;
  }
}

@keyframes shimmer {
  to {
    background-position: -200% 0;
  }
}
</style>
