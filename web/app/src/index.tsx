import '@/index.css';
import '@/shared/styles/shadcn.css';
import { QueryClientProvider } from '@tanstack/react-query';
import { ReactQueryDevtools } from '@tanstack/react-query-devtools';
import { createRoot } from 'react-dom/client';
import HmApp from '@/App/components/App';
import isProduction from '@/shared/utils/isProduction';
import queryClient from '@/shared/utils/queryClient';

if (import.meta.env.DEV) {
  await import('@/shared/utils/initTracer');
}

const container = document.getElementById('root');

const root = createRoot(container!);

root.render(
  <QueryClientProvider client={queryClient}>
    <HmApp />
    <ReactQueryDevtools initialIsOpen={false} />
  </QueryClientProvider>,
);

const { default: initSentry } = await import('@/shared/utils/initSentry');
initSentry();

if (isProduction()) {
  const { default: initGoogleAnalytics } = await import('@/shared/utils/initGoogleAnalytics');
  initGoogleAnalytics();

  const { default: initPostHog } = await import('@/shared/utils/initPostHog');
  initPostHog();
}
