// https://vitest.dev/config

import { defineConfig } from 'vitest/config';

export default defineConfig({
  // Same conditions as Node.js, so tests and dependencies load one copy of graphql
  ssr: { resolve: { conditions: ['node', 'module-sync'] } },
  test: {
    globals: true,
    include: ['src/**/*.test.ts'],
    coverage: {
      provider: 'v8',
    },
  },
});
