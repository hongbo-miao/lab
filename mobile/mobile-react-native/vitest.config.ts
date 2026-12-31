// https://vitest.dev/config

import reactNative from '@wojtekmaj/vitest-react-native/testing-library';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  plugins: [reactNative()],
  test: {
    globals: true,
    include: ['src/**/*.test.tsx'],
    coverage: {
      provider: 'v8',
    },
  },
});
