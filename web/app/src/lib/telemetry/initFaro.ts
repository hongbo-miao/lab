import config from '$lib/config';
import { getWebInstrumentations, initializeFaro } from '@grafana/faro-web-sdk';
import { TracingInstrumentation } from '@grafana/faro-web-tracing';
import { registerInstrumentations } from '@opentelemetry/instrumentation';
import { DocumentLoadInstrumentation } from '@opentelemetry/instrumentation-document-load';

const initFaro = (): void => {
  initializeFaro({
    ...config.faroOptions,
    instrumentations: [...getWebInstrumentations(), new TracingInstrumentation()],
  });
  // The page load span joins the trace of the server through the traceparent meta tag
  registerInstrumentations({ instrumentations: [new DocumentLoadInstrumentation()] });
};

export default initFaro;
