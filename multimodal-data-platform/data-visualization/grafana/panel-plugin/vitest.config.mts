// https://vitest.dev/config

import { defineConfig } from 'vitest/config';

export default defineConfig({
  resolve: { tsconfigPaths: true },
  test: {
    globals: true,
    environment: 'jsdom',
    include: ['src/**/*.test.{ts,tsx}'],
    // Grafana packages import CSS, which Node.js can't load
    server: { deps: { inline: [/@grafana\//] } },
    coverage: {
      provider: 'v8',
    },
  },
});
