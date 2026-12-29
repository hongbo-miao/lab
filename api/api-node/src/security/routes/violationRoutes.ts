import type { FastifyPluginAsync } from 'fastify';
import reportCSPViolation from '../controllers/reportCSPViolation.js';
import reportTo from '../controllers/reportTo.js';

const HANDLER_TIMEOUT = 5000; // 5s

const violationRoutes: FastifyPluginAsync = async (app) => {
  app.addContentTypeParser(
    ['application/csp-report', 'application/reports+json'],
    { parseAs: 'string' },
    app.getDefaultJsonParser('error', 'error'),
  );

  app.post('/report-csp-violation', { handlerTimeout: HANDLER_TIMEOUT }, reportCSPViolation);
  app.post('/report-to', { handlerTimeout: HANDLER_TIMEOUT }, reportTo);
};

export default violationRoutes;
