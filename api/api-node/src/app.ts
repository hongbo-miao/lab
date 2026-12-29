import { randomUUID } from 'node:crypto';
import * as Sentry from '@sentry/node';
import Fastify, { type FastifyBaseLogger, LogController } from 'fastify';
import config from './config.js';
import handleError from './error/controllers/handleError.js';
import handleGraphQL from './graphQL/controllers/handleGraphQL.js';
import incomingRequestCounterPlugin from './log/plugins/incomingRequestCounterPlugin.js';
import networkErrorLoggingPlugin from './log/plugins/networkErrorLoggingPlugin.js';
import reportToPlugin from './log/plugins/reportToPlugin.js';
import requestIDPlugin from './log/plugins/requestIDPlugin.js';
import responseTimePlugin from './log/plugins/responseTimePlugin.js';
import logger from './log/utils/logger.js';
import corsPlugin from './security/plugins/corsPlugin.js';
import helmetPlugin from './security/plugins/helmetPlugin.js';
import rateLimitPlugin from './security/plugins/rateLimitPlugin.js';
import redis from './security/utils/redis.js';
import apiRoutes from './shared/routes/apiRoutes.js';

const app = Fastify({
  loggerInstance: logger as FastifyBaseLogger,
  logController: new LogController({ disableRequestLogging: config.shouldHideHttpLog }),
  requestIdHeader: 'x-request-id',
  genReqId: () => randomUUID(),
});

Sentry.setupFastifyErrorHandler(app);
app.setErrorHandler(handleError);

app.register(incomingRequestCounterPlugin);
app.register(corsPlugin);
app.register(reportToPlugin);
app.register(networkErrorLoggingPlugin);
app.register(helmetPlugin);
app.register(requestIDPlugin);
app.register(responseTimePlugin);
app.register(rateLimitPlugin, { redis });
app.all('/graphql', handleGraphQL);
app.register(apiRoutes, { prefix: '/api' });

export default app;
