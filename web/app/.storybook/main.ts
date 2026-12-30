import type { StorybookConfig } from '@storybook/svelte-vite';

const config: StorybookConfig = {
  stories: ['../src/**/*.stories.ts'],
  addons: ['@chromatic-com/storybook'],
  framework: {
    name: '@storybook/svelte-vite',
    options: {},
  },
};

export default config;
