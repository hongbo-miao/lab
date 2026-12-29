// https://oxc.rs/docs/guide/usage/linter/config.html

import { defineConfig } from 'oxlint';
import baseConfig from '../../.config/oxlint.config.ts';

export default defineConfig({
  extends: [baseConfig],
  plugins: ['eslint', 'import', 'jest', 'oxc', 'typescript', 'unicorn'],
  env: { jest: true, node: true },
  rules: {
    'jest/expect-expect': 'off',
    'jest/no-alias-methods': 'error',
    'jest/no-commented-out-tests': 'error',
    'jest/no-deprecated-functions': 'error',
    'jest/no-done-callback': 'error',
    'jest/no-identical-title': 'error',
    'jest/no-interpolation-in-snapshots': 'error',
    'jest/no-jasmine-globals': 'error',
    'jest/no-mocks-import': 'error',
    'jest/no-test-prefixes': 'error',
  },
});
