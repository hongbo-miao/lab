import config from '$lib/config';
import * as Sentry from '@sentry/svelte';

const initSentry = (): void => {
  Sentry.init({ ...config.sentryOptions, integrations: [Sentry.browserTracingIntegration()] });
};

export default initSentry;
