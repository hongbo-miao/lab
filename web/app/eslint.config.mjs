// https://eslint.org/docs/latest/use/configure/configuration-files

import { fixupConfigRules } from '@eslint/compat';
import eslint from '@eslint/js';
import tanstackQueryPlugin from '@tanstack/eslint-plugin-query';
import tanstackRouterPlugin from '@tanstack/eslint-plugin-router';
import vitestPlugin from '@vitest/eslint-plugin';
import { defineConfig } from 'eslint/config';
import importXPlugin from 'eslint-plugin-import-x';
import jestDomPlugin from 'eslint-plugin-jest-dom';
import jsxA11yPlugin from 'eslint-plugin-jsx-a11y';
import prettierPluginRecommended from 'eslint-plugin-prettier/recommended';
import reactPlugin from 'eslint-plugin-react';
import reactHooksPlugin from 'eslint-plugin-react-hooks';
import reactRefreshPlugin from 'eslint-plugin-react-refresh';
import securityPlugin from 'eslint-plugin-security';
import storybookPlugin from 'eslint-plugin-storybook';
import testingLibraryPlugin from 'eslint-plugin-testing-library';
import globals from 'globals';
import typescriptEslint from 'typescript-eslint';

export default defineConfig([
  {
    // https://eslint.org/docs/latest/use/configure/ignore#the-eslintignore-file
    ignores: [
      // Anywhere
      '**/*.DotSettings.user',
      '**/*.aliases',
      '**/*.asv',
      '**/*.cache',
      '**/*.cf',
      '**/*.ghw',
      '**/*.iml',
      '**/*.lvlps',
      '**/*.mexmaca64',
      '**/*.mexmaci64',
      '**/*.pdf',
      '**/*.slxc',
      '**/*.swc/**/*',
      '**/*.tfstate',
      '**/*.unsealed.yaml',
      '**/*_pb2.py',
      '**/.DS_Store',
      '**/.ansible/**/*',
      '**/.claude/**/*',
      '**/.coverage',
      '**/.coverage/**/*',
      '**/.deepeval/**/*',
      '**/.env.*.local',
      '**/.generated/**/*',
      '**/.gitkeep',
      '**/.idea/**/*',
      '**/.lake/**/*',
      '**/.pytest_cache/**/*',
      '**/.ruff_cache/**/*',
      '**/.terraform/**/*',
      '**/.vagrant/**/*',
      '**/.venv/**/*',
      '**/.vscode/**/*',
      '**/AGENTS.md',
      '**/MUJOCO_LOG.TXT',
      '**/__pycache__/**/*',
      '**/build/**/*',
      '**/certificates/**/*',
      '**/cmake-build-debug/**/*',
      '**/codegen/**/*',
      '**/coverage.xml',
      '**/coverage/**/*',
      '**/data/**/*',
      '**/dependency-reduced-pom.xml',
      '**/dist/**/*',
      '**/models/**/*',
      '**/node_modules/**/*',
      '**/output/**/*',
      '**/secrets.auto.tfvars',
      '**/slprj/**/*',
      '**/target/**/*',

      // eslint.config.mjs specific
      '.lighthouseci/**/*',
      'dist/**/*',
      'src/components/ui/**/*',
      'storybook-static/**/*',
      'tmp/**/*',
    ],
  },
  {
    files: ['**/*.{cjs,mjs,ts,tsx}'],
    extends: [
      eslint.configs.recommended,
      typescriptEslint.configs.recommended,
      importXPlugin.flatConfigs.recommended,
      importXPlugin.flatConfigs.typescript,
      vitestPlugin.configs.recommended,
      jestDomPlugin.configs['flat/recommended'],
      jsxA11yPlugin.flatConfigs.recommended,
      fixupConfigRules([reactPlugin.configs.flat.recommended, reactPlugin.configs.flat['jsx-runtime']]),
      reactHooksPlugin.configs.flat.recommended,
      reactRefreshPlugin.configs.vite,
      tanstackQueryPlugin.configs['flat/recommended'],
      tanstackRouterPlugin.configs['flat/recommended'],
      testingLibraryPlugin.configs['flat/react'],
      securityPlugin.configs.recommended,
    ],
    languageOptions: {
      ecmaVersion: 'latest',
      globals: {
        ...globals.browser,
        ...globals.node,
        ...globals.vitest,
      },
    },
    settings: {
      'import-x/resolver': {
        typescript: {
          alwaysTryTypes: true,
          project: 'tsconfig.json',
        },
      },
      react: {
        version: 'detect',
      },
    },
    rules: {
      'import-x/extensions': [
        'error',
        'ignorePackages',
        {
          ts: 'never',
          tsx: 'never',
        },
      ],
      'import-x/no-extraneous-dependencies': [
        'error',
        {
          devDependencies: true,
        },
      ],
      'import-x/no-named-as-default-member': 'off',
      'import-x/order': [
        'error',
        {
          // https://github.com/un-ts/eslint-plugin-import-x/blob/master/docs/rules/order.md#groups-array
          groups: ['builtin', 'external', 'parent', 'sibling', 'index'],
          alphabetize: {
            order: 'asc',
          },
          'newlines-between': 'never',
        },
      ],
      'multiline-comment-style': ['error', 'starred-block'],
      'react/jsx-filename-extension': [
        'error',
        {
          extensions: ['.tsx'],
        },
      ],
      'react/prop-types': 'off',
      'react-refresh/only-export-components': 'error',
      'security/detect-non-literal-fs-filename': 'off',
      'security/detect-object-injection': 'off',
      'spaced-comment': [
        'error',
        'always',
        {
          markers: ['/'],
        },
      ],
      '@typescript-eslint/no-shadow': 'error',
      '@typescript-eslint/no-use-before-define': 'error',
      'vitest/expect-expect': 'off',
    },
  },
  storybookPlugin.configs['flat/recommended'],
  // scripts
  {
    files: ['scripts/**/*.ts'],
    rules: {
      'import-x/no-unresolved': 'off',
    },
  },
  prettierPluginRecommended, // Make sure this is last
]);
