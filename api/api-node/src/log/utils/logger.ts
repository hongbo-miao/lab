import { trace } from '@opentelemetry/api';
import pino from 'pino';

const logger = pino(
  {
    // https://getpino.io/#/docs/redaction
    redact: ['buffer'],
    mixin: () => {
      const spanContext = trace.getActiveSpan()?.spanContext();
      return spanContext == null ? {} : { trace_id: spanContext.traceId, span_id: spanContext.spanId };
    },
  },
  pino.destination({
    minLength: 4096, // Bytes. Buffer before writing
    sync: false,
  }),
);

/*
 * Asynchronously flush periodically to keep the buffer empty in periods of low activity
 * https://github.com/pinojs/pino/blob/master/docs/asynchronous.md#log-loss-prevention
 */
setInterval(() => {
  logger.flush();
}, 10e3).unref(); // 10s

export default logger;
