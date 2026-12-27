import '@/index.css';
import '@/shared/styles/shadcn.css';
import { QueryClientProvider } from '@tanstack/react-query';
import { ReactQueryDevtools } from '@tanstack/react-query-devtools';
import { createRoot } from 'react-dom/client';
import HmApp from '@/App/components/App';
import queryClient from '@/shared/utils/queryClient';

if (import.meta.env.DEV) {
  import('@/shared/utils/initTracer');
}
import('@/shared/utils/initSentry').then(({ default: initSentry }) => initSentry());

const container = document.getElementById('root');

const root = createRoot(container!);

root.render(
  <QueryClientProvider client={queryClient}>
    <HmApp />
    <ReactQueryDevtools initialIsOpen={false} />
  </QueryClientProvider>,
);
