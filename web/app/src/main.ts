import './app.css';
import '$lib/styles/tailwind.css';
import { mount } from 'svelte';
import App from './App.svelte';

mount(App, { target: document.getElementById('app')! });

const { default: initSentry } = await import('$lib/telemetry/initSentry');
initSentry();

if (import.meta.env.PROD) {
  const { default: initFaro } = await import('$lib/telemetry/initFaro');
  initFaro();
  const { default: initPostHog } = await import('$lib/telemetry/initPostHog');
  initPostHog();
}
