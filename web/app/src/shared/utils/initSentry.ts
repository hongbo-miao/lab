import * as Sentry from '@sentry/react';
import config from '@/config';

const initSentry = (): void => {
  Sentry.init({ ...config.sentryOptions, integrations: [Sentry.browserTracingIntegration()] });
};

export default initSentry;
