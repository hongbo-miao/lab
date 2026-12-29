// OpenTelemetry needs to be setup before importing other modules
import './reliability/utils/initTracer.js';
import closeWithGrace from 'close-with-grace';
import app from './app.js';
import config from './config.js';
import initPostgres from './dataSources/postgres/seeds/initPostgres.js';
import initSentry from './log/utils/initSentry.js';
import logger from './log/utils/logger.js';

initSentry();
// The site works without PostgreSQL, only sign-in and user queries need it
initPostgres().catch((err) => logger.error({ err }, 'initPostgres'));

const { nodeEnv, port } = config;

closeWithGrace({ logger }, async ({ err }) => {
  if (err != null) {
    logger.error({ err }, 'closeWithGrace');
  }
  await app.close();
});

await app.listen({ host: '0.0.0.0', port });
logger.info({ nodeEnv, port }, 'env');
