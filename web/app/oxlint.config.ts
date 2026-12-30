// https://oxc.rs/docs/guide/usage/linter/config.html

import { defineConfig } from 'oxlint';
import baseConfig from '../../.config/oxlint.config.ts';

export default defineConfig({
  extends: [baseConfig],
  plugins: ['eslint', 'import', 'oxc', 'typescript', 'unicorn', 'vitest'],
  env: { browser: true, node: true },
  ignorePatterns: ['src/components/ui/**'],
  rules: {
    'vitest/expect-expect': 'off',
    'vitest/no-commented-out-tests': 'error',
    'vitest/no-identical-title': 'error',
    'vitest/no-import-node-test': 'error',
    'vitest/no-interpolation-in-snapshots': 'error',
    'vitest/no-mocks-import': 'error',
    'vitest/no-unneeded-async-expect-function': 'error',
    'vitest/prefer-called-exactly-once-with': 'error',
  },
});
