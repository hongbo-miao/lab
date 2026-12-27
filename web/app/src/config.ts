import type * as Sentry from '@sentry/react';
import type { PostHogConfig } from 'posthog-js';

const { MODE, VITE_SERVER_WEB_SOCKET_PROTOCOL } = import.meta.env;

if (MODE !== 'development' && MODE !== 'production' && MODE !== 'test') {
  throw new Error('Failed to read MODE.');
}
if (VITE_SERVER_WEB_SOCKET_PROTOCOL == null || VITE_SERVER_WEB_SOCKET_PROTOCOL === '') {
  throw new Error('Failed to read VITE_SERVER_WEB_SOCKET_PROTOCOL.');
}

type Config = {
  nodeEnv: 'development' | 'production' | 'test';
  githubUrl: string;
  serverWebSocketBaseUrl: string;
  googleAnalyticsOptions: {
    measurementId: string;
  };
  postHogOptions: {
    projectToken: string;
    config: Partial<PostHogConfig>;
  };
  sentryOptions: Sentry.BrowserOptions;
};

const config: Config = {
  nodeEnv: MODE,
  githubUrl: 'https://github.com/hongbo-miao/lab',
  serverWebSocketBaseUrl: `${VITE_SERVER_WEB_SOCKET_PROTOCOL}://${window.location.host}`,
  googleAnalyticsOptions: {
    measurementId: 'G-R8L0BGVJ04',
  },
  postHogOptions: {
    projectToken: 'phc_ugwZe232VAhXBu8jxW5WcNJSpVDyXNvRXZCTrmWCVGu2',
    config: {
      api_host: 'https://us.i.posthog.com',
      defaults: '2026-08-30',
    },
  },
  sentryOptions: {
    dsn: 'https://a0ff55d9ee00403ca144425a33c318eb@o379185.ingest.sentry.io/4504195581018112',
    environment: MODE,
    tracesSampleRate: 1.0,
  },
};

export default config;
