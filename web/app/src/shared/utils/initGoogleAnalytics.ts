import config from '@/config';

declare global {
  interface Window {
    dataLayer?: unknown[];
  }
}

// Google's script only reads commands pushed as an `arguments` object
const gtag: (...command: unknown[]) => void = function gtag() {
  window.dataLayer = window.dataLayer ?? [];
  window.dataLayer.push(arguments);
};

const initGoogleAnalytics = (): void => {
  const { measurementId } = config.googleAnalyticsOptions;
  gtag('js', new Date());
  gtag('config', measurementId);

  const script = document.createElement('script');
  script.async = true;
  script.src = `https://www.googletagmanager.com/gtag/js?id=${measurementId}`;
  document.head.append(script);
};

export default initGoogleAnalytics;
