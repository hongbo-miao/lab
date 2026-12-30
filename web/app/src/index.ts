import '@/index.css';
import '@/shared/styles/shadcn.css';
import { mount } from 'svelte';
import HmApp from '@/App/components/App.svelte';
import isProduction from '@/shared/utils/isProduction';

mount(HmApp, { target: document.getElementById('root')! });

const { default: initSentry } = await import('@/shared/utils/initSentry');
initSentry();

if (isProduction()) {
  const { default: initFaro } = await import('@/shared/utils/initFaro');
  initFaro();
  const { default: initPostHog } = await import('@/shared/utils/initPostHog');
  initPostHog();
}
