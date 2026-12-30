<script lang="ts">
  import { QueryClientProvider } from '@tanstack/svelte-query';
  import { SvelteQueryDevtools } from '@tanstack/svelte-query-devtools';
  import { Router } from 'sv-router';
  import '@/router';
  import queryClient from '@/shared/utils/queryClient';
</script>

<QueryClientProvider client={queryClient}>
  <Router />
  <SvelteQueryDevtools initialIsOpen={false} />
</QueryClientProvider>
