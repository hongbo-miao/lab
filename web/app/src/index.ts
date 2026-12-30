import '@/index.css';
import '@/shared/styles/tailwind.css';
import { mount } from 'svelte';
import HmHome from '@/Home/components/Home.svelte';
import isProduction from '@/shared/utils/isProduction';

mount(HmHome, { target: document.getElementById('root')! });

const { default: initSentry } = await import('@/shared/utils/initSentry');
initSentry();

if (isProduction()) {
  const { default: initFaro } = await import('@/shared/utils/initFaro');
  initFaro();
  const { default: initPostHog } = await import('@/shared/utils/initPostHog');
  initPostHog();
}
