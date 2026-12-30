import { createRouter } from 'sv-router';
import HmNotFound from '@/shared/components/NotFound.svelte';

export const { navigate, p, route } = createRouter({
  '/': () => import('@/Home/components/Home.svelte'),
  '/emergency': () => import('@/Emergency/components/Emergency.svelte'),
  '*': HmNotFound,
});
