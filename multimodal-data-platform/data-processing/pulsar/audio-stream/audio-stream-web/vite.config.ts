import { resolve } from 'node:path';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [svelte()],
  optimizeDeps: {
    exclude: ['@shiguredo/rnnoise-wasm'],
  },
  server: {
    port: 5173,
    proxy: {
      '/token': 'http://localhost:8080',
    },
  },
  // Vite's default format reads `self.location`, which doesn't exist in an audio worklet
  worker: {
    format: 'es',
  },
  resolve: {
    alias: {
      $lib: resolve(import.meta.dirname, './src/lib'),
    },
  },
});
