import * as Sentry from '@sentry/svelte';
import config from '@/config';

const initSentry = (): void => {
  Sentry.init({ ...config.sentryOptions, integrations: [Sentry.browserTracingIntegration()] });
};

export default initSentry;
