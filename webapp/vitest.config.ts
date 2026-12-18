import { fileURLToPath, URL } from 'node:url';
import { defineConfig } from 'vitest/config';

// Unit tests for the content pipeline, redirects and worker helpers (Node environment, no Vue)
export default defineConfig({
  resolve: {
    // Same as vite.config.ts
    alias: {
      '~/': fileURLToPath(new URL('./src/', import.meta.url))
    }
  },
  test: {
    environment: 'node',
    include: ['plugins/**/*.test.ts', 'src/**/*.test.ts', 'worker/**/*.test.ts'],
    testTimeout: 30000
  }
});
