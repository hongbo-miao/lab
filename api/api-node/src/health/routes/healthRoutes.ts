import type { FastifyPluginAsync } from 'fastify';
import checkHealth from '../utils/checkHealth.js';

const healthRoutes: FastifyPluginAsync = async (app) => {
  app.get('/health', { logLevel: 'warn', config: { rateLimit: false } }, async () => ({
    status: 'ok',
    ...(await checkHealth()),
  }));
};

export default healthRoutes;
