// https://eslint.org/docs/latest/use/configure/configuration-files

import { fixupConfigRules } from '@eslint/compat';
import grafanaConfig from '@grafana/eslint-config';
import { defineConfig } from 'eslint/config';
import playwrightPlugin from 'eslint-plugin-playwright';

export default defineConfig([
  fixupConfigRules(grafanaConfig),
  {
    files: ['src/**/*.{ts,tsx}'],
    languageOptions: {
      parserOptions: {
        project: './tsconfig.json',
      },
    },
    rules: {
      'react/prop-types': 'off',
      '@typescript-eslint/no-deprecated': 'error',
    },
  },
  {
    files: ['tests/**/*.{ts,tsx}'],
    extends: [playwrightPlugin.configs['flat/recommended']],
  },
]);
