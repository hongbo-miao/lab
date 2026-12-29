// https://oxc.rs/docs/guide/usage/linter/config.html

import securityPlugin from 'eslint-plugin-security';
import { defineConfig } from 'oxlint';
import baseConfig from '../oxlint.config.ts';

export default defineConfig({
  extends: [baseConfig],
  plugins: ['eslint', 'import', 'oxc', 'typescript', 'unicorn'],
  jsPlugins: ['eslint-plugin-security'],
  env: { node: true },
  rules: {
    ...securityPlugin.configs.recommended.rules,
    'security/detect-non-literal-fs-filename': 'off',
    'security/detect-object-injection': 'off',
  },
});
