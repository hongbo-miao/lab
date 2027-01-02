import { resolve } from 'node:path';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [svelte()],
  server: {
    port: 5173,
    proxy: {
      '/token': 'http://localhost:8080',
      '/stream': 'http://localhost:8080',
      '/hls': {
        target: 'http://localhost:9000',
        // Mirrors the Caddyfile's /hls -> /livekit-hls rewrite so local `pnpm run dev`
        // hits the same bucket path as the in-cluster proxy.
        rewrite: (path) => path.replace(/^\/hls/, '/livekit-hls'),
      },
    },
  },
  resolve: {
    alias: {
      $lib: resolve(import.meta.dirname, './src/lib'),
    },
  },
});
