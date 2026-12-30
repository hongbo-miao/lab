import { resolve } from 'node:path';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import tailwindcss from '@tailwindcss/vite';
import { svelteTesting } from '@testing-library/svelte/vite';
import { defineConfig } from 'vite';
// https://vite.dev/config
export default defineConfig({
  plugins: [svelte(), tailwindcss(), svelteTesting()],
  server: {
    port: 62470,
  },
  test: {
    globals: true,
    environment: 'jsdom',
    coverage: {
      provider: 'v8',
      reporter: ['text', 'html'],
    },
  },
  resolve: {
    alias: {
      $lib: resolve(import.meta.dirname, './src/lib'),
    },
  },
});
