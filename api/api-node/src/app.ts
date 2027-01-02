import { randomUUID } from 'node:crypto';
import websocket from '@fastify/websocket';
import * as Sentry from '@sentry/node';
import Fastify, { type FastifyBaseLogger, LogController } from 'fastify';
import config from './config.js';
import handleError from './error/controllers/handleError.js';
import graphQLRoutes from './graphQL/routes/graphQLRoutes.js';
import healthRoutes from './health/routes/healthRoutes.js';
import incomingRequestCounterPlugin from './log/plugins/incomingRequestCounterPlugin.js';
import networkErrorLoggingPlugin from './log/plugins/networkErrorLoggingPlugin.js';
import reportToPlugin from './log/plugins/reportToPlugin.js';
import requestIDPlugin from './log/plugins/requestIDPlugin.js';
import responseTimePlugin from './log/plugins/responseTimePlugin.js';
import logger from './log/utils/logger.js';
import corsPlugin from './security/plugins/corsPlugin.js';
import helmetPlugin from './security/plugins/helmetPlugin.js';
import rateLimitPlugin from './security/plugins/rateLimitPlugin.js';
import valkey from './security/utils/valkey.js';
import apiRoutes from './shared/routes/apiRoutes.js';

const app = Fastify({
  loggerInstance: logger as FastifyBaseLogger,
  logController: new LogController({ disableRequestLogging: config.shouldHideHttpLog }),
  trustProxy: ['loopback', 'linklocal', 'uniquelocal'],
  requestIdHeader: 'x-request-id',
  genReqId: () => randomUUID(),
});

Sentry.setupFastifyErrorHandler(app);
app.setErrorHandler(handleError);

app.register(websocket); // Must be before the other plugins, so that it closes the connections they reject
app.register(incomingRequestCounterPlugin);
app.register(corsPlugin);
app.register(reportToPlugin);
app.register(networkErrorLoggingPlugin);
app.register(helmetPlugin);
app.register(requestIDPlugin);
app.register(responseTimePlugin);
app.register(rateLimitPlugin, { valkey });
app.register(healthRoutes);
app.register(graphQLRoutes);
app.register(apiRoutes, { prefix: '/api' });

export default app;
