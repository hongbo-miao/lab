// https://oxc.rs/docs/guide/usage/linter/config.html

import { defineConfig } from 'oxlint';
import baseConfig from '../../.config/oxlint.config.ts';

export default defineConfig({
  extends: [baseConfig],
  plugins: ['eslint', 'import', 'oxc', 'react', 'typescript', 'unicorn', 'vitest'],
  env: { browser: true },
  rules: {
    'react/display-name': 'error',
    'react/jsx-no-comment-textnodes': 'error',
    'react/jsx-no-target-blank': 'error',
    'react/no-unescaped-entities': 'error',
    'react/no-unknown-property': 'error',
    'react/rules-of-hooks': 'error',
    'react/unsupported-syntax': 'error',
    'react/jsx-filename-extension': ['error', { extensions: ['.tsx'] }],
    'vitest/no-commented-out-tests': 'error',
    'vitest/no-identical-title': 'error',
    'vitest/no-import-node-test': 'error',
    'vitest/no-interpolation-in-snapshots': 'error',
    'vitest/no-mocks-import': 'error',
    'vitest/no-unneeded-async-expect-function': 'error',
    'vitest/prefer-called-exactly-once-with': 'error',
  },
});
