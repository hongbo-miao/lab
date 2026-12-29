// https://oxc.rs/docs/guide/usage/linter/config.html

import { defineConfig } from 'oxlint';
import baseConfig from '../../.config/oxlint.config.ts';

export default defineConfig({
  extends: [baseConfig],
  plugins: ['eslint', 'import', 'jest', 'oxc', 'react', 'typescript', 'unicorn'],
  env: { browser: true, jest: true },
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
    'react/display-name': 'error',
    'react/jsx-no-comment-textnodes': 'error',
    'react/jsx-no-target-blank': 'error',
    'react/no-unescaped-entities': 'error',
    'react/no-unknown-property': 'error',
    'react/rules-of-hooks': 'error',
    'react/unsupported-syntax': 'error',
    'react/jsx-filename-extension': ['error', { extensions: ['.tsx'] }],
  },
});
